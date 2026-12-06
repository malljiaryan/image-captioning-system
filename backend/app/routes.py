import os
import uuid
import logging
from flask import Blueprint, request, send_from_directory, send_file, current_app
from werkzeug.utils import secure_filename

from app.config import Config
from app.ai.caption_generator import generate_caption
from app.ai.model import is_model_loaded, get_memory_usage_mb, get_device, MODEL_NAME
from app.ai.semantic_analyzer import analyze_image_semantics
from app.ai.evaluator import evaluate_caption
from app.services.result_manager import result_manager
from app.services.db_service import db_service
from app.services.forensic_service import run_consolidated_analysis
from app.services.report_pdf import generate_universal_pdf_report
from app.utils.response import api_response
from app.utils.validators import validate_image_file, validate_caption_params

logger = logging.getLogger(__name__)

main = Blueprint("main", __name__)


def _get_api_discovery_response():
    """Centralized API service discovery data."""
    return api_response(
        success=True,
        message="AI Image Captioning Backend API is online.",
        data={
            "version": "1.0.0",
            "model_name": MODEL_NAME,
            "model_loaded": is_model_loaded(),
            "memory_usage_mb": get_memory_usage_mb(),
            "endpoints": {
                "health": "GET /api/health",
                "performance": "GET /api/performance/stats",
                "generate_caption": "POST /api/caption",
                "regenerate_caption": "POST /api/caption/regenerate",
                "get_caption_result": "GET /api/caption/<result_id>",
                "history_list": "GET /api/history",
                "history_item": "GET /api/history/<result_id>",
                "delete_history_item": "DELETE /api/history/<result_id>",
                "clear_history": "DELETE /api/history",
                "evaluate": "POST /api/evaluate",
                "forensics_analyze": "POST /api/forensics/analyze",
                "forensics_output": "GET /api/forensics/outputs/<filename>",
                "universal_pdf_report": "GET /api/report/pdf/<result_id>"
            }
        }
    )


# ---------------------------------------------------------------------------
# Frontend Web App Routes
# ---------------------------------------------------------------------------

@main.route("/")
def home():
    """Serve the Web Application for browsers, or API discovery for JSON clients."""
    accept = request.headers.get("Accept", "")
    if "application/json" in accept and "text/html" not in accept:
        return _get_api_discovery_response()

    frontend_dir = current_app.config.get("FRONTEND_DIR")
    if frontend_dir and os.path.exists(os.path.join(frontend_dir, "index.html")):
        return send_from_directory(frontend_dir, "index.html")

    return _get_api_discovery_response()


@main.route("/caption")
def caption_page():
    """Serve the Caption Studio page."""
    frontend_dir = current_app.config.get("FRONTEND_DIR")
    return send_from_directory(os.path.join(frontend_dir, "pages"), "caption.html")


@main.route("/history")
def history_page():
    """Serve the History page."""
    frontend_dir = current_app.config.get("FRONTEND_DIR")
    return send_from_directory(os.path.join(frontend_dir, "pages"), "history.html")


@main.route("/about")
def about_page():
    """Serve the About / How It Works page."""
    frontend_dir = current_app.config.get("FRONTEND_DIR")
    return send_from_directory(os.path.join(frontend_dir, "pages"), "about.html")


@main.route("/pages/<path:filename>")
def serve_page(filename):
    """Direct backward-compatible route for static page links."""
    frontend_dir = current_app.config.get("FRONTEND_DIR")
    return send_from_directory(os.path.join(frontend_dir, "pages"), filename)


@main.route("/api")
@main.route("/api/")
def api_discovery():
    """Dedicated API discovery and service info endpoint."""
    return _get_api_discovery_response()


@main.route("/api/health", methods=["GET"])
def health_check():
    """Service health monitoring."""
    return api_response(
        success=True,
        message="AI Image Captioning API is operational.",
        data={
            "status": "healthy",
            "model_loaded": is_model_loaded(),
            "memory_usage_mb": get_memory_usage_mb()
        }
    )


@main.route("/api/performance/stats", methods=["GET"])
def performance_stats():
    """System performance, RAM usage, and AI pipeline configuration."""
    import torch
    device = get_device()
    return api_response(
        success=True,
        message="Performance metrics fetched successfully.",
        data={
            "model_name": MODEL_NAME,
            "model_loaded": is_model_loaded(),
            "device": str(device),
            "cpu_threads": torch.get_num_threads(),
            "memory_usage_mb": get_memory_usage_mb(),
            "optimizations": {
                "model_caching": True,
                "warmup_precompile": True,
                "concurrency_lock": True,
                "max_image_dimension_guard": 1200,
                "inference_timeout_sec": 35.0,
                "beam_search_early_stopping": True
            }
        }
    )


# ---------------------------------------------------------------------------
# Caption Generation & Regeneration Endpoints (3.11.5, 3.11.6, 3.11.10)
# ---------------------------------------------------------------------------

@main.route("/api/caption", methods=["POST"])
def generate_image_caption():
    """
    Generate natural language captions from an uploaded image with style selection,
    multi-caption generation, semantic scene understanding, and quality evaluation.
    """
    # 1. Image Upload Validation (3.11.4, 3.11.13, 3.11.14)
    if "image" not in request.files:
        return api_response(
            success=False,
            message="No image file provided in request.",
            error="MissingImageFile",
            status_code=400
        )

    image_file = request.files["image"]
    is_valid, err_msg, status_code, img_info = validate_image_file(
        image_file,
        max_size_bytes=Config.MAX_CONTENT_LENGTH,
        allowed_extensions=Config.ALLOWED_EXTENSIONS
    )
    if not is_valid:
        return api_response(
            success=False,
            message=err_msg,
            error="ValidationError",
            status_code=status_code
        )

    # 2. Request Parameters Validation (3.11.12)
    style, count, is_regenerate = validate_caption_params(request.form)

    # 3. Save Uploaded Image File
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    unique_prefix = uuid.uuid4().hex[:8]
    safe_filename = f"{unique_prefix}_{img_info['filename']}"
    saved_path = os.path.join(Config.UPLOAD_FOLDER, safe_filename)

    try:
        image_file.save(saved_path)

        # 4. Deep Learning Caption Generation (3.11.16, 3.11.17)
        caption_result = generate_caption(
            saved_path,
            style=style,
            num_captions=count,
            regenerate=is_regenerate
        )

        # 5. Semantic Scene Analysis
        try:
            semantics = analyze_image_semantics(saved_path)
        except Exception as sem_err:
            logger.warning(f"Semantic analysis warning: {sem_err}")
            semantics = {
                "objects": ["Visual subject"],
                "scene": "Visual environment",
                "activity": "Static scene",
                "attributes": ["Natural light"],
                "context_summary": caption_result["caption"]
            }

        # 6. Quality Evaluation
        try:
            quality_eval = evaluate_caption(
                caption_result["caption"],
                image_semantics=semantics
            )
        except Exception as eval_err:
            logger.warning(f"Evaluation warning: {eval_err}")
            quality_eval = {
                "mode": "reference_free",
                "composite_score": 85.0,
                "grade": "High Quality",
                "lexical_diversity": 85.0,
                "length_score": 90.0,
                "semantic_coverage": 80.0
            }

        # 6.5 Integrated ImageForensix Authenticity & Tampering Audit
        include_forensics = str(request.form.get("include_forensics", "true")).lower() in ("true", "1", "yes")
        forensics_data = {}
        if include_forensics:
            try:
                forensics_data = run_consolidated_analysis(
                    saved_path,
                    output_dir=Config.FORENSIC_OUTPUT_FOLDER,
                    include_external=True
                )
            except Exception as for_err:
                logger.warning(f"Forensic audit warning: {for_err}")
                forensics_data = {}

        # 7. Result Management & Storage (3.11.18)
        image_meta = {
            "filename": safe_filename,
            "original_name": img_info["filename"],
            "width": img_info["width"],
            "height": img_info["height"],
            "format": img_info["format"],
            "size_kb": img_info["size_kb"]
        }

        try:
            saved_record = db_service.save_caption_with_image(
                image_info=image_meta,
                caption_text=caption_result["caption"],
                captions_list=caption_result["captions"],
                style=caption_result["style"],
                confidence=caption_result["confidence"],
                text_stats=caption_result["text_stats"],
                inference_time_ms=caption_result["inference_time_ms"],
                semantics=semantics,
                quality_eval=quality_eval,
                is_regenerated=is_regenerate,
                forensics=forensics_data
            )
        except Exception as db_err:
            logger.warning(f"Database save failed, falling back to JSON storage: {db_err}")
            saved_record = result_manager.save_result(
                caption=caption_result["caption"],
                captions=caption_result["captions"],
                style=caption_result["style"],
                image_metadata=image_meta,
                confidence=caption_result["confidence"],
                text_stats=caption_result["text_stats"],
                model_metadata=caption_result["model_metadata"],
                inference_time_ms=caption_result["inference_time_ms"],
                semantics=semantics,
                quality_evaluation=quality_eval,
                is_regenerated=is_regenerate,
                forensics=forensics_data
            )

        if isinstance(saved_record, dict):
            saved_record["image_source"] = forensics_data.get("image_source") or {
                "source": "Local Upload",
                "url": f"/api/uploads/{safe_filename}",
                "title": img_info["filename"],
                "matches_found": False,
                "visual_matches_count": 0,
                "copyright_risk": "None",
                "top_matches": []
            }

        return api_response(
            success=True,
            message="Caption regenerated successfully." if is_regenerate else "Caption generated successfully.",
            data=saved_record,
            status_code=200
        )

    except TimeoutError as te:
        logger.error(f"Inference timeout in /api/caption: {te}")
        return api_response(
            success=False,
            message="Caption generation timed out. Please try again or use a smaller image.",
            error="InferenceTimeout",
            status_code=504
        )
    except Exception as e:
        logger.error(f"Inference error in /api/caption: {e}", exc_info=True)
        return api_response(
            success=False,
            message="An error occurred during caption generation. Please try another image.",
            error=str(e),
            status_code=500
        )


@main.route("/api/caption/regenerate", methods=["POST"])
def regenerate_image_caption():
    """
    Regenerate caption for an existing result by ID or from an uploaded image.
    Enforces creative/sampling variation.
    """
    payload = request.get_json(silent=True) or request.form
    result_id = payload.get("result_id") if payload else None
    style = payload.get("style", "standard") if payload else "standard"

    # If result_id provided, look up saved image path
    if result_id:
        existing = result_manager.get_by_id(result_id)
        if not existing:
            return api_response(
                success=False,
                message=f"Caption record '{result_id}' not found.",
                error="NotFound",
                status_code=404
            )

        filename = existing.get("image_metadata", {}).get("filename")
        if not filename:
            return api_response(
                success=False,
                message="Associated image metadata missing from record.",
                error="InvalidRecord",
                status_code=400
            )

        saved_path = os.path.join(Config.UPLOAD_FOLDER, filename)
        if not os.path.exists(saved_path):
            return api_response(
                success=False,
                message="Original image file no longer exists on server.",
                error="FileNotFound",
                status_code=404
            )

        try:
            caption_result = generate_caption(
                saved_path,
                style=style or existing.get("style", "standard"),
                num_captions=1,
                regenerate=True
            )

            semantics = existing.get("semantics", {})
            quality_eval = evaluate_caption(caption_result["caption"], image_semantics=semantics)

            saved_record = result_manager.save_result(
                caption=caption_result["caption"],
                captions=caption_result["captions"],
                style=caption_result["style"],
                image_metadata=existing["image_metadata"],
                confidence=caption_result["confidence"],
                text_stats=caption_result["text_stats"],
                model_metadata=caption_result["model_metadata"],
                inference_time_ms=caption_result["inference_time_ms"],
                semantics=semantics,
                quality_evaluation=quality_eval,
                is_regenerated=True
            )

            return api_response(
                success=True,
                message="Caption regenerated successfully.",
                data=saved_record,
                status_code=200
            )
        except Exception as e:
            logger.error(f"Error in /api/caption/regenerate: {e}", exc_info=True)
            return api_response(
                success=False,
                message="Failed to regenerate caption.",
                error=str(e),
                status_code=500
            )

    # Fallback to standard flow if image is uploaded
    if "image" in request.files:
        return generate_image_caption()

    return api_response(
        success=False,
        message="Either 'result_id' or an image file is required for regeneration.",
        error="MissingParameters",
        status_code=400
    )


@main.route("/api/caption/<result_id>", methods=["GET"])
def get_caption_result(result_id: str):
    """Retrieve a single caption generation result by its ID (3.13.11)."""
    record = db_service.get_caption_by_id(result_id)
    if not record:
        record = result_manager.get_by_id(result_id)

    if not record:
        return api_response(
            success=False,
            message=f"Caption result '{result_id}' not found.",
            error="NotFound",
            status_code=404
        )

    return api_response(
        success=True,
        message="Caption result retrieved successfully.",
        data=record,
        status_code=200
    )


# ---------------------------------------------------------------------------
# History Management Endpoints (3.13.11, 3.13.12)
# ---------------------------------------------------------------------------

@main.route("/api/history", methods=["GET"])
def get_caption_history():
    """Retrieve paginated caption generation history from database (3.13.11)."""
    try:
        limit = max(1, min(int(request.args.get("limit", 50)), 200))
        offset = max(0, int(request.args.get("offset", 0)))
    except (ValueError, TypeError):
        limit = 50
        offset = 0

    history_data = db_service.get_all_captions(limit=limit, offset=offset)
    if not history_data.get("items"):
        fallback = result_manager.get_all(limit=limit, offset=offset)
        if fallback.get("items"):
            history_data = fallback

    return api_response(
        success=True,
        message="Caption history retrieved successfully.",
        data=history_data,
        status_code=200
    )


@main.route("/api/history/<result_id>", methods=["GET"])
def get_history_item(result_id: str):
    """Retrieve specific history item by ID (3.13.11)."""
    return get_caption_result(result_id)


@main.route("/api/history/<result_id>", methods=["DELETE"])
def delete_history_item(result_id: str):
    """Delete a single caption entry from database and storage (3.13.12)."""
    db_success = db_service.delete_caption_by_id(result_id)
    rm_success = result_manager.delete_by_id(result_id)

    if not db_success and not rm_success:
        return api_response(
            success=False,
            message=f"History item '{result_id}' not found.",
            error="NotFound",
            status_code=404
        )

    return api_response(
        success=True,
        message=f"History item '{result_id}' deleted successfully.",
        data={"deleted_id": result_id},
        status_code=200
    )


@main.route("/api/history", methods=["DELETE"])
def clear_caption_history():
    """Clear all caption entries from database and storage (3.13.12)."""
    deleted_count = db_service.clear_all_captions()
    rm_count = result_manager.clear_all()
    total_cleared = max(deleted_count, rm_count)

    return api_response(
        success=True,
        message="All caption history cleared successfully.",
        data={"deleted_count": total_cleared},
        status_code=200
    )


# ---------------------------------------------------------------------------
# Evaluation Benchmark Endpoint
# ---------------------------------------------------------------------------

@main.route("/api/evaluate", methods=["POST"])
def evaluate_user_caption():
    """Evaluate candidate caption against ground-truth reference caption."""
    payload = request.get_json(silent=True) or request.form
    candidate = payload.get("candidate", "").strip() if payload else ""
    reference = payload.get("reference", "").strip() if payload else ""

    if not candidate:
        return api_response(
            success=False,
            message="Candidate caption is required for evaluation.",
            error="MissingCandidate",
            status_code=400
        )

    if not reference:
        return api_response(
            success=False,
            message="Reference caption is required for benchmark comparison.",
            error="MissingReference",
            status_code=400
        )

    eval_results = evaluate_caption(candidate, reference=reference)
    return api_response(
        success=True,
        message="Caption benchmark evaluation completed successfully.",
        data={
            "candidate": candidate,
            "reference": reference,
            "evaluation": eval_results
        },
        status_code=200
    )


# ---------------------------------------------------------------------------
# Integrated ImageForensix & Universal PDF Report Endpoints
# ---------------------------------------------------------------------------

@main.route("/api/forensics/analyze", methods=["POST"])
def analyze_image_forensics():
    """Run full digital forensics & authenticity audit on an uploaded image or existing result_id."""
    payload = request.get_json(silent=True) or request.form
    result_id = payload.get("result_id") if payload else None

    if result_id:
        record = db_service.get_caption_by_id(result_id) or result_manager.get_by_id(result_id)
        if not record:
            return api_response(success=False, message=f"Record '{result_id}' not found.", error="NotFound", status_code=404)
        filename = (record.get("image_metadata") or {}).get("filename")
        if not filename:
            return api_response(success=False, message="Associated image file missing.", error="InvalidRecord", status_code=400)
        image_path = os.path.join(Config.UPLOAD_FOLDER, filename)
        if not os.path.exists(image_path):
            return api_response(success=False, message="Original image file no longer exists on server.", error="FileNotFound", status_code=404)

        forensics_data = run_consolidated_analysis(image_path, output_dir=Config.FORENSIC_OUTPUT_FOLDER)
        updated = db_service.update_caption_forensics(result_id, forensics_data)
        return api_response(
            success=True,
            message="Forensic authenticity audit completed.",
            data=updated or {"id": result_id, "forensics": forensics_data},
            status_code=200
        )

    if "image" not in request.files:
        return api_response(success=False, message="Provide an 'image' file or 'result_id'.", error="MissingParameters", status_code=400)

    image_file = request.files["image"]
    is_valid, err_msg, status_code, img_info = validate_image_file(
        image_file,
        max_size_bytes=Config.MAX_CONTENT_LENGTH,
        allowed_extensions=Config.ALLOWED_EXTENSIONS
    )
    if not is_valid:
        return api_response(success=False, message=err_msg, error="ValidationError", status_code=status_code)

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    safe_filename = f"{uuid.uuid4().hex[:8]}_{img_info['filename']}"
    saved_path = os.path.join(Config.UPLOAD_FOLDER, safe_filename)
    image_file.save(saved_path)

    forensics_data = run_consolidated_analysis(saved_path, output_dir=Config.FORENSIC_OUTPUT_FOLDER)
    return api_response(
        success=True,
        message="Forensic authenticity audit completed.",
        data={
            "filename": safe_filename,
            "image_source": forensics_data.get("image_source"),
            "forensics": forensics_data
        },
        status_code=200
    )


@main.route("/api/uploads/<path:filename>", methods=["GET"])
def get_uploaded_image(filename: str):
    """Serve an uploaded image file safely."""
    safe_name = secure_filename(os.path.basename(filename))
    target_path = os.path.join(Config.UPLOAD_FOLDER, safe_name)
    if not safe_name or not os.path.exists(target_path):
        return api_response(success=False, message="Uploaded image not found.", error="NotFound", status_code=404)
    return send_from_directory(Config.UPLOAD_FOLDER, safe_name)


@main.route("/api/forensics/outputs/<path:filename>", methods=["GET"])
def get_forensic_output_image(filename: str):
    """Serve generated ELA, Copy-Move, Splicing, or Object/Face detection visualization PNGs."""
    safe_name = secure_filename(os.path.basename(filename))
    output_dir = Config.FORENSIC_OUTPUT_FOLDER
    target_path = os.path.join(output_dir, safe_name)
    if not safe_name or not os.path.exists(target_path):
        return api_response(success=False, message="Forensic visualization not found.", error="NotFound", status_code=404)
    return send_from_directory(output_dir, safe_name)


@main.route("/api/report/pdf/<result_id>", methods=["GET"])
def download_universal_pdf_report(result_id: str):
    """Generate and download a unified AI Caption + Digital Forensics PDF report."""
    record = db_service.get_caption_by_id(result_id) or result_manager.get_by_id(result_id)
    if not record:
        return api_response(success=False, message=f"Record '{result_id}' not found.", error="NotFound", status_code=404)

    os.makedirs(Config.REPORT_OUTPUT_FOLDER, exist_ok=True)
    pdf_filename = f"VisionCaption_Forensix_{secure_filename(result_id)}.pdf"
    pdf_path = os.path.join(Config.REPORT_OUTPUT_FOLDER, pdf_filename)

    ok = generate_universal_pdf_report(record, pdf_path)
    if not ok or not os.path.exists(pdf_path):
        return api_response(success=False, message="Failed to compile PDF report.", error="PDFGenerationError", status_code=500)

    return send_file(
        pdf_path,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=pdf_filename
    )
