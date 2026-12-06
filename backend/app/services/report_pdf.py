import os
import uuid
import datetime
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle


def _esc(val, default="N/A"):
    if val is None or val == "":
        return escape(str(default))
    return escape(str(val))


def generate_universal_pdf_report(record: dict, output_path: str) -> bool:
    """
    Generates a unified PDF report combining AI Image Captioning, Semantic Scene Analysis,
    NLP Quality Evaluation, and Full Digital Forensic & Authenticity Audit.
    """
    try:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=28,
            leftMargin=28,
            topMargin=18,
            bottomMargin=20,
        )
        story = []

        title_style = ParagraphStyle(
            name="EnterpriseTitle",
            fontName="Helvetica-Bold",
            fontSize=15,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=2,
            leading=18,
        )
        subtitle_style = ParagraphStyle(
            name="EnterpriseSubtitle",
            fontName="Helvetica",
            fontSize=7.5,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=6,
        )
        section_header = ParagraphStyle(
            name="SectionHeader",
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=6,
            spaceAfter=3,
        )
        normal_style = ParagraphStyle(
            name="Norm",
            fontName="Helvetica",
            fontSize=7.5,
            textColor=colors.HexColor("#334155"),
            leading=10,
        )
        normal_bold = ParagraphStyle(
            name="NormBold",
            fontName="Helvetica-Bold",
            fontSize=7.5,
            textColor=colors.HexColor("#0F172A"),
            leading=10,
        )

        report_uuid = str(uuid.uuid4())
        gen_dt = datetime.datetime.now().strftime("%d %b %Y, %I:%M:%S %p")
        cap_id = _esc(record.get("id", "cap_unknown"))
        caption_text = _esc(record.get("caption", "No caption generated."))
        style_name = _esc(record.get("style", "standard")).upper()
        conf = record.get("confidence", {}) or {}
        conf_score = conf.get("score", 0.0)
        conf_level = _esc(conf.get("level", "Normal"))
        inf_ms = record.get("inference_time_ms", 0.0)
        img_meta = record.get("image_metadata", {}) or {}
        semantics = record.get("semantics", {}) or {}
        qual_eval = record.get("quality_evaluation", {}) or {}
        forensics = record.get("forensics", {}) or {}

        auth_score = forensics.get("authenticity_score", 100.0 if not forensics else 0.0)
        risk_level = str(forensics.get("risk_level", "Not Audited"))
        verdict_str = _esc(forensics.get("verdict", "Captioning Complete (Forensic scan not run)"))

        if "High" in risk_level:
            risk_color = "#EF4444"
        elif "Medium" in risk_level:
            risk_color = "#F59E0B"
        else:
            risk_color = "#10B981"

        # Header
        header_data = [
            [
                Paragraph("<b>VisionCaption &amp; Forensix Universal Intelligence Report</b>", title_style),
                Paragraph(
                    f"<font color='#0284C7'><b>UNIFIED AI &amp; FORENSIC AUDIT</b></font><br/>"
                    f"<font color='#0F172A'><b>Record: {cap_id}</b></font>",
                    ParagraphStyle("HRight", fontName="Helvetica", fontSize=8, alignment=2),
                ),
            ],
            [
                Paragraph("MULTIMODAL DEEP LEARNING CAPTIONING + DIGITAL AUTHENTICITY VERIFICATION", subtitle_style),
                Paragraph(
                    f"<font color='#64748B'>Report UUID: {report_uuid}</font>",
                    ParagraphStyle("HRight2", fontName="Helvetica", fontSize=6.5, alignment=2),
                ),
            ],
        ]
        header_table = Table(header_data, colWidths=[370, 186])
        header_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(header_table)

        # 1. Executive Summary
        story.append(Paragraph("1. EXECUTIVE SUMMARY &amp; ASSET OVERVIEW", section_header))
        dims = f"{img_meta.get('width', '--')}x{img_meta.get('height', '--')} ({img_meta.get('size_kb', '--')} KB)"
        exec_data = [
            [
                Paragraph("Source File", normal_bold),
                Paragraph(_esc(img_meta.get("original_name") or img_meta.get("filename")), normal_style),
                Paragraph("Authenticity Score", normal_bold),
                Paragraph(f"<b>{auth_score}%</b>" if forensics else "N/A", normal_style),
            ],
            [
                Paragraph("Dimensions &amp; Size", normal_bold),
                Paragraph(_esc(dims), normal_style),
                Paragraph("Forensic Risk Level", normal_bold),
                Paragraph(f"<font color='{risk_color}'><b>{_esc(risk_level)}</b></font>", normal_style),
            ],
            [
                Paragraph("Generated Timestamp", normal_bold),
                Paragraph(_esc(gen_dt), normal_style),
                Paragraph("Forensic Verdict", normal_bold),
                Paragraph(verdict_str, normal_style),
            ],
        ]
        exec_table = Table(exec_data, colWidths=[105, 170, 110, 171])
        exec_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("PADDING", (0, 0), (-1, -1), 3),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(exec_table)
        story.append(Spacer(1, 4))

        # 2. AI Caption & Semantic Scene Understanding
        story.append(Paragraph("2. AI IMAGE CAPTIONING &amp; SEMANTIC SCENE INTELLIGENCE", section_header))
        objs = ", ".join(semantics.get("objects", [])) or "None"
        attrs = ", ".join(semantics.get("attributes", [])) or "None"
        cap_data = [
            [Paragraph("Generated Caption", normal_bold), Paragraph(f"<b>\"{caption_text}\"</b>", normal_style)],
            [
                Paragraph("Style &amp; Confidence", normal_bold),
                Paragraph(
                    f"Style: {style_name} | Confidence: {conf_score}% ({conf_level}) | "
                    f"Inference: {inf_ms} ms | Quality Score: {qual_eval.get('composite_score', 0)}/100 ({_esc(qual_eval.get('grade', 'Standard'))})",
                    normal_style,
                ),
            ],
            [
                Paragraph("Semantic Scene", normal_bold),
                Paragraph(
                    f"Scene: {_esc(semantics.get('scene'))} | Activity: {_esc(semantics.get('activity'))} | "
                    f"Objects: {_esc(objs)} | Attributes: {_esc(attrs)}",
                    normal_style,
                ),
            ],
        ]
        cap_table = Table(cap_data, colWidths=[115, 441])
        cap_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("PADDING", (0, 0), (-1, -1), 3.5),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
        ]))
        story.append(cap_table)
        story.append(Spacer(1, 4))

        if forensics:
            ela = forensics.get("error_level_analysis", {}) or {}
            copymove = forensics.get("copy_move_forgery", {}) or {}
            splicing = forensics.get("image_splicing", {}) or {}
            noise = forensics.get("noise_compression", {}) or {}
            quality = forensics.get("image_quality", {}) or {}
            synthetic = forensics.get("synthetic_detection", {}) or {}
            ocr = forensics.get("ocr_extraction", {}) or {}
            objects = forensics.get("object_face_detection", {}) or {}
            metadata = forensics.get("metadata_extraction", {}) or {}
            hashes = forensics.get("fingerprints", {}) or {}
            rev = forensics.get("reverse_search", {}) or {}
            sub_dur = (forensics.get("processing_statistics", {}) or {}).get("subsystem_durations_ms", {}) or {}

            # 3. Forensic Matrix
            story.append(Paragraph("3. DIGITAL FORENSIC &amp; TAMPERING MATRIX", section_header))
            matrix_rows = [
                [
                    Paragraph("Forensic Module", normal_bold),
                    Paragraph("Empirical Measurements", normal_bold),
                    Paragraph("Status", normal_bold),
                    Paragraph("Latency", normal_bold),
                ],
                [
                    Paragraph("Error Level Analysis (ELA)", normal_style),
                    Paragraph(f"Max Pixel Delta: {ela.get('max_difference', 0)} (Mean: {ela.get('mean_difference', 0)})", normal_style),
                    Paragraph(_esc(ela.get("suspicious_status", "Clean")), normal_style),
                    Paragraph(f"{sub_dur.get('ela_scan_ms', 0)} ms", normal_style),
                ],
                [
                    Paragraph("Copy-Move Detection (ORB)", normal_style),
                    Paragraph(f"Matched Keypoint Pairs: {copymove.get('matched_points_count', 0)} (Conf: {copymove.get('confidence_score', 0)}%)", normal_style),
                    Paragraph("<font color='#EF4444'>Cloned</font>" if copymove.get("copy_move_detected") else "Clean", normal_style),
                    Paragraph(f"{sub_dur.get('copymove_scan_ms', 0)} ms", normal_style),
                ],
                [
                    Paragraph("Image Splicing Detection", normal_style),
                    Paragraph(f"Suspicious Regions: {splicing.get('suspicious_regions_count', 0)} (Conf: {splicing.get('confidence_score', 0)}%)", normal_style),
                    Paragraph("<font color='#EF4444'>Spliced</font>" if splicing.get("splicing_detected") else "Clean", normal_style),
                    Paragraph(f"{sub_dur.get('splicing_scan_ms', 0)} ms", normal_style),
                ],
                [
                    Paragraph("Noise &amp; Compression", normal_style),
                    Paragraph(f"Noise StdDev: {noise.get('global_noise_level', 0.0)} | Double JPEG: {noise.get('multiple_compression_detected', False)}", normal_style),
                    Paragraph(_esc(noise.get("noise_uniformity", "Uniform")), normal_style),
                    Paragraph(f"{sub_dur.get('noise_scan_ms', 0)} ms", normal_style),
                ],
                [
                    Paragraph("Image Quality Metrics", normal_style),
                    Paragraph(
                        f"Sharpness: {quality.get('sharpness_score', 0.0):.1f}% | "
                        f"Contrast: {quality.get('contrast_level', 0.0):.1f}% | "
                        f"Brightness: {quality.get('brightness_level', 0.0):.1f}",
                        normal_style,
                    ),
                    Paragraph(_esc(quality.get("overall_quality", "High")), normal_style),
                    Paragraph(f"{sub_dur.get('quality_scan_ms', 0)} ms", normal_style),
                ],
                [
                    Paragraph("Object &amp; Face Detection", normal_style),
                    Paragraph(f"Faces: {objects.get('faces_detected', 0)}, Objects/Contours: {objects.get('total_objects_found', 0)}", normal_style),
                    Paragraph("Completed", normal_style),
                    Paragraph(f"{sub_dur.get('objects_scan_ms', 0)} ms", normal_style),
                ],
                [
                    Paragraph("OCR Text Extraction", normal_style),
                    Paragraph(f"Words: {ocr.get('word_count', 0)} | Preview: {_esc((ocr.get('text_extracted') or 'None')[:80])}", normal_style),
                    Paragraph("Extracted" if ocr.get("word_count", 0) > 0 else "No Text", normal_style),
                    Paragraph(f"{sub_dur.get('ocr_scan_ms', 0)} ms", normal_style),
                ],
                [
                    Paragraph("AI Synthetic Detection", normal_style),
                    Paragraph(
                        f"AI Prob: {synthetic.get('synthetic_probability', 'N/A')}% | "
                        f"Status: {_esc(synthetic.get('error', 'Evaluated'))}",
                        normal_style,
                    ),
                    Paragraph("AI Generated" if synthetic.get("is_ai_generated") else "Natural / Unverified", normal_style),
                    Paragraph(f"{sub_dur.get('synthetic_scan_ms', 0)} ms", normal_style),
                ],
                [
                    Paragraph("Reverse Image Search", normal_style),
                    Paragraph(f"Matches: {rev.get('visual_matches_count', rev.get('matches_found', 0))} | {_esc(rev.get('error', 'Completed'))}", normal_style),
                    Paragraph(_esc(rev.get("copyright_risk", "No Risk")), normal_style),
                    Paragraph(f"{sub_dur.get('reverse_search_ms', 0)} ms", normal_style),
                ],
            ]
            matrix_table = Table(matrix_rows, colWidths=[125, 265, 96, 70])
            matrix_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("PADDING", (0, 0), (-1, -1), 2.5),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]))
            story.append(matrix_table)
            story.append(Spacer(1, 4))

            # 4. EXIF Metadata & Fingerprints
            story.append(Paragraph("4. EXIF METADATA &amp; CRYPTOGRAPHIC FINGERPRINTS", section_header))
            meta_fp_data = [
                [
                    Paragraph("Camera / Device", normal_bold),
                    Paragraph(_esc(f"{metadata.get('device_manufacturer', 'Unknown')} {metadata.get('camera_model', '')}".strip()), normal_style),
                    Paragraph("Metadata Trust", normal_bold),
                    Paragraph(f"<b>{forensics.get('metadata_trust_score', 0.0)}%</b>", normal_style),
                ],
                [
                    Paragraph("Capture Date &amp; Software", normal_bold),
                    Paragraph(_esc(f"{metadata.get('date_captured', 'N/A')} | SW: {metadata.get('editing_software', 'None')}"), normal_style),
                    Paragraph("GPS Coordinates", normal_bold),
                    Paragraph(_esc(metadata.get("gps_location", "Not available")), normal_style),
                ],
                [
                    Paragraph("SHA-256 Digest", normal_bold),
                    Paragraph(_esc(hashes.get("sha256", "N/A")), normal_style),
                    Paragraph("Perceptual Hashes", normal_bold),
                    Paragraph(_esc(f"pHash: {hashes.get('phash', 'N/A')}\ndHash: {hashes.get('dhash', 'N/A')}\naHash: {hashes.get('ahash', 'N/A')}"), normal_style),
                ],
            ]
            meta_fp_table = Table(meta_fp_data, colWidths=[105, 195, 95, 161])
            meta_fp_table.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("PADDING", (0, 0), (-1, -1), 3),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F8FAFC")),
            ]))
            story.append(meta_fp_table)

        doc.build(story)
        return True
    except Exception as exc:
        print(f"Error generating universal PDF report: {exc}")
        return False
