/* =========================================
   CAPTION GENERATION & ADVANCED AI INTELLIGENCE
   Milestone 3.12: Frontend <-> Backend Integration
========================================= */

// ---------------------------------------------------------------------------
// 1. Configuration & Endpoints (3.12.1, 3.12.2, 3.12.9)
// ---------------------------------------------------------------------------
function getApiBaseUrl() {
    if (window.location.origin && window.location.origin.startsWith("http")) {
        // If served directly by Flask (port 5000) or standard web server (port 80/443 in production)
        if (window.location.port === "5000" || window.location.port === "" || window.location.port === "80" || window.location.port === "443") {
            return window.location.origin;
        }
        // If opened through a static dev server (e.g. VS Code Live Server on 5500, http.server on 8000, Vite, etc.)
        // route the API requests directly to the Flask backend on port 5000!
        return `${window.location.protocol}//${window.location.hostname}:5000`;
    }
    // Fallback for file:// or local files
    return "http://127.0.0.1:5000";
}

const API_BASE_URL = getApiBaseUrl();
const CAPTION_API_URL = `${API_BASE_URL}/api/caption`;
const REGENERATE_API_URL = `${API_BASE_URL}/api/caption/regenerate`;
const EVALUATE_API_URL = `${API_BASE_URL}/api/evaluate`;
const HISTORY_STORAGE_KEY = "visionCaptionHistory";

// ---------------------------------------------------------------------------
// 2. Centralized Frontend Application State (3.12.11)
// ---------------------------------------------------------------------------
const AppState = {
    status: "IDLE", // "IDLE" | "GENERATING" | "REGENERATING" | "SUCCESS" | "ERROR"
    resultId: null,
    currentStyle: "standard",
    numVariations: 1,
    lastResponseData: null,
    selectedVariationIndex: 0,
    loadingTimers: []
};

// ---------------------------------------------------------------------------
// 3. UI DOM Elements
// ---------------------------------------------------------------------------
const resultCard = document.getElementById("captionResultCard");
const resultText = document.getElementById("captionResult");
const loadingBox = document.getElementById("captionLoading");
const loadingText = loadingBox ? loadingBox.querySelector("p") : null;
const errorBox = document.getElementById("captionError");
const errorText = document.getElementById("captionErrorMessage");
const generateButton = document.getElementById("generateCaptionBtn");
const imageFileInput = document.getElementById("imageInput");
const removeButton = document.getElementById("removeImageBtn");
const imagePreviewElement = document.getElementById("imagePreview");

// Metadata & Action Elements
const copyCaptionBtn = document.getElementById("copyCaptionBtn");
const regenerateCaptionBtn = document.getElementById("regenerateCaptionBtn");
const exportTxtBtn = document.getElementById("exportTxtBtn");
const exportJsonBtn = document.getElementById("exportJsonBtn");
const metaInference = document.getElementById("metaInference");
const metaConfidence = document.getElementById("metaConfidence");
const metaDimensions = document.getElementById("metaDimensions");
const metaWordCount = document.getElementById("metaWordCount");
const metaModelTag = document.getElementById("metaModelTag");

// Comparison & Variations Elements
const comparisonContainer = document.getElementById("comparisonContainer");
const variationsGrid = document.getElementById("variationsGrid");
const multiCaptionToggle = document.getElementById("multiCaptionToggle");
const styleChips = document.querySelectorAll(".style-chip");

// Semantic Scene Intelligence Elements
const semanticCard = document.getElementById("semanticCard");
const detectedObjectsTags = document.getElementById("detectedObjectsTags");
const detectedSceneVal = document.getElementById("detectedSceneVal");
const detectedActivityVal = document.getElementById("detectedActivityVal");
const detectedAttributesTags = document.getElementById("detectedAttributesTags");

// Quality Benchmark & Evaluation Elements
const evaluationCard = document.getElementById("evaluationCard");
const evalScoreNum = document.getElementById("evalScoreNum");
const evalScoreGrade = document.getElementById("evalScoreGrade");
const evalScoreDesc = document.getElementById("evalScoreDesc");
const referenceCaptionInput = document.getElementById("referenceCaptionInput");
const runBenchmarkBtn = document.getElementById("runBenchmarkBtn");
const benchmarkResultsGrid = document.getElementById("benchmarkResultsGrid");
const metricBleu = document.getElementById("metricBleu");
const metricRouge = document.getElementById("metricRouge");
const metricMeteor = document.getElementById("metricMeteor");
const metricSimilarity = document.getElementById("metricSimilarity");

// Universal Dashboard & Forensics Elements
const forensicsToggle = document.getElementById("forensicsToggle");
const exportPdfBtn = document.getElementById("exportPdfBtn");
const universalDashboard = document.getElementById("universalDashboard");
const universalTabs = document.querySelectorAll(".universal-tab");
const universalPanels = document.querySelectorAll('#universalDashboard [role="tabpanel"]');
const forensicScoreBadge = document.getElementById("forensicScoreBadge");
const forensicScoreVal = document.getElementById("forensicScoreVal");
const forensicRiskPill = document.getElementById("forensicRiskPill");
const forensicVerdictText = document.getElementById("forensicVerdictText");
const forensicThreatChips = document.getElementById("forensicThreatChips");
const forensicMetaTrust = document.getElementById("forensicMetaTrust");
const forensicDuration = document.getElementById("forensicDuration");
const forensicHeatmapsGrid = document.getElementById("forensicHeatmapsGrid");
const forensicMatrixBody = document.getElementById("forensicMatrixBody");
const forensicHashesList = document.getElementById("forensicHashesList");
const forensicExifList = document.getElementById("forensicExifList");
const forensicQualityList = document.getElementById("forensicQualityList");
const forensicExternalList = document.getElementById("forensicExternalList");
const forensicSourceList = document.getElementById("forensicSourceList");
const forensicTopMatches = document.getElementById("forensicTopMatches");
const forensicOcrBox = document.getElementById("forensicOcrBox");


// ---------------------------------------------------------------------------
// 4. Style Selection (Short, Detailed, Creative, Standard)
// ---------------------------------------------------------------------------
styleChips.forEach(chip => {
    chip.addEventListener("click", () => {
        styleChips.forEach(c => c.classList.remove("active"));
        chip.classList.add("active");
        AppState.currentStyle = chip.dataset.style || "standard";
        console.log("[State] Style updated to:", AppState.currentStyle);
    });
});


// ---------------------------------------------------------------------------
// 5. UI State Management Helpers (3.12.3, 3.12.5, 3.12.11)
// ---------------------------------------------------------------------------
function resetCaptionUI() {
    AppState.status = "IDLE";
    AppState.resultId = null;
    AppState.lastResponseData = null;
    AppState.selectedVariationIndex = 0;
    stopLoadingProgress();

    resultCard.hidden = true;
    loadingBox.hidden = true;
    errorBox.hidden = true;
    if (universalDashboard) universalDashboard.hidden = true;
    if (comparisonContainer) comparisonContainer.hidden = true;
    if (semanticCard) semanticCard.hidden = true;
    if (evaluationCard) evaluationCard.hidden = true;
    if (benchmarkResultsGrid) benchmarkResultsGrid.hidden = true;

    resultText.textContent = "";
    generateButton.disabled = false;
    generateButton.textContent = "Generate Caption";

    if (copyCaptionBtn) {
        copyCaptionBtn.textContent = "📋 Copy Caption";
        copyCaptionBtn.classList.remove("copied");
    }
}

function showCaptionError(message) {
    AppState.status = "ERROR";
    stopLoadingProgress();

    loadingBox.hidden = true;
    errorText.textContent = message;
    errorBox.hidden = false;

    generateButton.disabled = false;
    generateButton.textContent = "Generate Caption";
    if (regenerateCaptionBtn) {
        regenerateCaptionBtn.disabled = false;
        regenerateCaptionBtn.textContent = "🔄 Regenerate";
    }
}

function startLoadingProgress(mode = "generate") {
    stopLoadingProgress();

    if (!loadingText) return;

    if (mode === "regenerate") {
        loadingText.textContent = "🔄 Sampling creative variations from BLIP model...";
        return;
    }

    const phases = [
        { delay: 0, text: "📤 Uploading image to server..." },
        { delay: 800, text: "🧠 Executing BLIP vision-language neural network..." },
        { delay: 2500, text: "🔍 Extracting visual semantics and scene context..." },
        { delay: 4200, text: "📊 Scoring caption quality & linguistic metrics..." },
        { delay: 7000, text: "⚡ Finalizing deep learning inference & response..." },
        { delay: 12000, text: "⏳ Processing complex visual tokens (CPU inference)..." }
    ];

    phases.forEach(p => {
        const timer = setTimeout(() => {
            if ((AppState.status === "GENERATING" || AppState.status === "REGENERATING") && loadingText) {
                loadingText.textContent = p.text;
            }
        }, p.delay);
        AppState.loadingTimers.push(timer);
    });
}

function stopLoadingProgress() {
    if (AppState.loadingTimers && AppState.loadingTimers.length > 0) {
        AppState.loadingTimers.forEach(t => clearTimeout(t));
        AppState.loadingTimers = [];
    }
}

function formatErrorMessage(err) {
    if (!navigator.onLine) {
        return "You appear to be offline. Please check your network connection.";
    }
    const msg = String(err.message || err || "");
    if (err.name === "AbortError") {
        return "⏱️ The AI request timed out. The server or model took longer than 45 seconds. Please ensure the backend is running and try again.";
    }
    if (err.name === "TypeError" && (msg.includes("fetch") || msg.includes("NetworkError") || msg.includes("Failed to fetch"))) {
        return "⚠️ Cannot connect to backend server. Please verify the Flask server is running at http://127.0.0.1:5000 (run 'python run.py' in the terminal).";
    }
    return msg || "An unexpected error occurred while communicating with the AI service.";
}


// ---------------------------------------------------------------------------
// 6. History Storage (Local fallback + Backend sync) (3.12.6, 3.12.7)
// ---------------------------------------------------------------------------
function saveCaptionToHistory(data, selectedCaption, thumbnailSrc) {
    try {
        const savedHistory = localStorage.getItem(HISTORY_STORAGE_KEY);
        let historyItems = savedHistory ? JSON.parse(savedHistory) : [];

        const now = new Date();
        const timeStr = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        const dateStr = `Today · ${timeStr}`;

        const newHistoryEntry = {
            id: data.id || Date.now(),
            icon: "✨",
            thumbnail: thumbnailSrc || null,
            caption: selectedCaption.caption,
            style: data.style || AppState.currentStyle,
            date: dateStr,
            confidence: selectedCaption.confidence ? `${selectedCaption.confidence.score}% (${selectedCaption.confidence.level})` : null,
            dimensions: data.image_metadata ? `${data.image_metadata.width}×${data.image_metadata.height}` : null,
            inferenceTime: data.inference_time_ms ? `${(data.inference_time_ms / 1000).toFixed(2)}s` : null,
            wordCount: selectedCaption.text_stats ? selectedCaption.text_stats.word_count : null,
            variationsCount: data.captions ? data.captions.length : 1,
            scene: data.semantics ? data.semantics.scene : null,
            qualityScore: data.quality_evaluation ? data.quality_evaluation.composite_score : null
        };

        historyItems.unshift(newHistoryEntry);
        if (historyItems.length > 100) historyItems = historyItems.slice(0, 100);
        localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(historyItems));
    } catch (err) {
        console.warn("Unable to cache caption to localStorage history:", err);
    }
}


// ---------------------------------------------------------------------------
// 7. Render Variations (Short, Detailed, Creative candidate cards)
// ---------------------------------------------------------------------------
function renderVariations(captions, data) {
    if (!comparisonContainer || !variationsGrid) return;

    if (!captions || captions.length <= 1) {
        comparisonContainer.hidden = true;
        return;
    }

    comparisonContainer.hidden = false;
    variationsGrid.innerHTML = "";

    captions.forEach((item, idx) => {
        const card = document.createElement("div");
        card.className = `variation-card ${idx === AppState.selectedVariationIndex ? "selected" : ""}`;
        card.dataset.index = idx;

        card.innerHTML = `
            <div class="variation-card-header">
                <span class="variation-tag">Variation ${item.id || idx + 1}</span>
                <span style="font-size: 11px; color: #64748b; font-weight: 600;">
                    🎯 ${item.confidence.score}%
                </span>
            </div>
            <div class="variation-text">${item.caption}</div>
            <div class="variation-meta">
                <span>📝 ${item.text_stats.word_count} words</span>
                <span>•</span>
                <span>${idx === AppState.selectedVariationIndex ? "✓ Selected" : "Click to select"}</span>
            </div>
        `;

        card.addEventListener("click", () => {
            selectVariation(idx, data);
        });

        variationsGrid.appendChild(card);
    });
}

function selectVariation(index, data) {
    if (!data.captions || !data.captions[index]) return;
    AppState.selectedVariationIndex = index;
    const selected = data.captions[index];

    resultText.textContent = selected.caption;

    if (metaConfidence) {
        metaConfidence.textContent = `${selected.confidence.score}% ${selected.confidence.level}`;
    }
    if (metaWordCount) {
        metaWordCount.textContent = `${selected.text_stats.word_count} words`;
    }

    const cards = variationsGrid.querySelectorAll(".variation-card");
    cards.forEach((card, idx) => {
        if (idx === index) {
            card.classList.add("selected");
            const metaSpan = card.querySelector(".variation-meta span:last-child");
            if (metaSpan) metaSpan.textContent = "✓ Selected";
        } else {
            card.classList.remove("selected");
            const metaSpan = card.querySelector(".variation-meta span:last-child");
            if (metaSpan) metaSpan.textContent = "Click to select";
        }
    });

    const thumbnailSrc = imagePreviewElement && imagePreviewElement.src ? imagePreviewElement.src : null;
    saveCaptionToHistory(data, selected, thumbnailSrc);
}


// ---------------------------------------------------------------------------
// 8. Render Semantic Intelligence & Quality Evaluation
// ---------------------------------------------------------------------------
function renderSemantics(semantics) {
    if (!semanticCard || !semantics) return;

    if (detectedObjectsTags) {
        detectedObjectsTags.innerHTML = "";
        const objects = semantics.objects || [];
        objects.forEach(obj => {
            const span = document.createElement("span");
            span.className = "semantic-tag";
            span.textContent = obj;
            detectedObjectsTags.appendChild(span);
        });
    }

    if (detectedSceneVal) {
        detectedSceneVal.textContent = semantics.scene || "Visual environment";
    }

    if (detectedActivityVal) {
        detectedActivityVal.textContent = semantics.activity || "Static scene";
    }

    if (detectedAttributesTags) {
        detectedAttributesTags.innerHTML = "";
        const attributes = semantics.attributes || [];
        attributes.forEach(attr => {
            const span = document.createElement("span");
            span.className = "semantic-tag";
            span.textContent = attr;
            detectedAttributesTags.appendChild(span);
        });
    }

    semanticCard.hidden = false;
}

function renderEvaluation(evalData) {
    if (!evaluationCard || !evalData) return;

    const score = evalData.composite_score || 0;

    if (evalScoreNum) {
        evalScoreNum.textContent = score;
    }

    const circle = document.querySelector(".score-circle");
    if (circle) {
        let strokeColor = "#2563eb";
        if (score >= 80) strokeColor = "#10b981";
        else if (score >= 60) strokeColor = "#3b82f6";
        else strokeColor = "#f59e0b";
        circle.style.stroke = strokeColor;
    }

    if (evalScoreGrade) {
        evalScoreGrade.textContent = evalData.grade || "High Quality";
    }

    if (evalScoreDesc) {
        evalScoreDesc.textContent = `AI Quality Index: Lexical diversity (${evalData.lexical_diversity || 85}%), grammar integrity, and semantic coverage.`;
    }

    if (benchmarkResultsGrid) {
        benchmarkResultsGrid.hidden = true;
    }

    evaluationCard.hidden = false;
}


// ---------------------------------------------------------------------------
// 9. Core Caption Generation & Regeneration Pipeline (3.12.1, 3.12.2, 3.12.9, 3.12.10)
// ---------------------------------------------------------------------------
async function processCaptionGeneration(isRegenerate = false) {
    const imageFile = imageFileInput.files[0];

    // Check if we can use existing backend result_id for regeneration
    const canRegenerateFromBackend = isRegenerate && AppState.resultId;

    if (!imageFile && !canRegenerateFromBackend) {
        showCaptionError("Please select or upload an image first.");
        return;
    }

    errorBox.hidden = true;
    loadingBox.hidden = false;

    if (isRegenerate) {
        AppState.status = "REGENERATING";
        startLoadingProgress("regenerate");
        if (regenerateCaptionBtn) {
            regenerateCaptionBtn.disabled = true;
            regenerateCaptionBtn.textContent = "⏳ Regenerating...";
        }
    } else {
        AppState.status = "GENERATING";
        startLoadingProgress("generate");
        resultCard.hidden = true;
        if (universalDashboard) universalDashboard.hidden = true;
        if (semanticCard) semanticCard.hidden = true;
        if (evaluationCard) evaluationCard.hidden = true;
        generateButton.disabled = true;
        generateButton.textContent = "Generating Caption...";
    }

    const wantMultiple = multiCaptionToggle && multiCaptionToggle.checked;
    const count = wantMultiple ? 3 : 1;
    const wantForensics = !forensicsToggle || forensicsToggle.checked;

    const abortController = new AbortController();
    const timeoutHandle = setTimeout(() => abortController.abort(), 45000);

    try {
        let response;

        // Path A: Regenerate using backend ID (instant on-disk image lookup)
        if (canRegenerateFromBackend) {
            console.log(`[API] Calling ${REGENERATE_API_URL} with result_id: ${AppState.resultId}`);
            response = await fetch(REGENERATE_API_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    result_id: AppState.resultId,
                    style: AppState.currentStyle
                }),
                signal: abortController.signal
            });
        }
        // Path B: Standard Generation / Upload Form Data
        else {
            const formData = new FormData();
            formData.append("image", imageFile);
            formData.append("style", AppState.currentStyle);
            formData.append("count", count.toString());
            formData.append("include_forensics", wantForensics ? "true" : "false");
            if (isRegenerate) formData.append("regenerate", "true");

            console.log(`[API] Posting image to ${CAPTION_API_URL} (style=${AppState.currentStyle}, count=${count})`);
            response = await fetch(CAPTION_API_URL, {
                method: "POST",
                body: formData,
                signal: abortController.signal
            });
        }

        let resJson = null;
        try {
            const rawText = await response.text();
            resJson = rawText && rawText.trim() ? JSON.parse(rawText) : null;
        } catch (jsonErr) {
            console.warn("[API Warning] Response was not valid JSON:", jsonErr);
        }

        console.log("[API] Backend response:", resJson);

        if (!response.ok || !resJson || !resJson.success) {
            let errMsg = resJson && resJson.message ? resJson.message : null;
            if (!errMsg) {
                if (response.status === 404) {
                    errMsg = `Cannot connect to AI endpoint at ${CAPTION_API_URL}. Please ensure the backend Flask server is running at http://127.0.0.1:5000 (run 'python run.py' in the terminal).`;
                } else if (response.status === 0 || !response.status) {
                    errMsg = `Network error connecting to ${API_BASE_URL}. Please verify your connection and ensure the Flask server is running.`;
                } else {
                    errMsg = `AI service returned HTTP ${response.status} (${response.statusText || 'Error'}). Please check the backend console.`;
                }
            }
            throw new Error(errMsg);
        }

        // Extract result entity (support both data envelope and flat)
        const data = resJson.data || resJson;

        AppState.status = "SUCCESS";
        AppState.resultId = data.id || null;
        AppState.lastResponseData = data;
        AppState.selectedVariationIndex = 0;
        stopLoadingProgress();

        const primary = (data.captions && data.captions[0]) ? data.captions[0] : {
            caption: data.caption,
            confidence: data.confidence,
            text_stats: data.text_stats
        };

        // 1. Render Primary Caption
        resultText.textContent = primary.caption || "A photograph displaying visual elements.";

        // 2. Render Multiple Variations if present
        if (data.captions && data.captions.length > 1) {
            renderVariations(data.captions, data);
        } else if (comparisonContainer) {
            comparisonContainer.hidden = true;
        }

        // 3. Render Metadata Badges
        if (metaInference && data.inference_time_ms) {
            const timeSec = (data.inference_time_ms / 1000).toFixed(2);
            metaInference.textContent = `${timeSec}s`;
        }

        if (metaConfidence && primary.confidence) {
            metaConfidence.textContent = `${primary.confidence.score}% ${primary.confidence.level}`;
        }

        if (metaDimensions && data.image_metadata) {
            metaDimensions.textContent = `${data.image_metadata.width} × ${data.image_metadata.height}`;
        }

        if (metaWordCount && primary.text_stats) {
            metaWordCount.textContent = `${primary.text_stats.word_count} words`;
        }

        if (metaModelTag) {
            const styleLabel = AppState.currentStyle.charAt(0).toUpperCase() + AppState.currentStyle.slice(1);
            metaModelTag.textContent = `BLIP (${styleLabel})`;
        }

        // 4. Render Semantic Scene Understanding, Quality Score & Forensics
        if (data.semantics) renderSemantics(data.semantics);
        if (data.quality_evaluation) renderEvaluation(data.quality_evaluation);
        renderForensics(data.forensics || {});
        if (universalDashboard) universalDashboard.hidden = false;

        // 5. Save to History (local cache + backend sync)
        const thumbnailSrc = imagePreviewElement && imagePreviewElement.src ? imagePreviewElement.src : null;
        saveCaptionToHistory(data, primary, thumbnailSrc);

        // 6. Reveal Result Card
        loadingBox.hidden = true;
        resultCard.hidden = false;

        // Visual flash for regenerated feedback
        if (isRegenerate) {
            resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }

    } catch (error) {
        console.error("[API Error] Caption process failed:", error);
        showCaptionError(formatErrorMessage(error));
    } finally {
        clearTimeout(timeoutHandle);
        generateButton.disabled = false;
        generateButton.textContent = "Generate Caption";
        if (regenerateCaptionBtn) {
            regenerateCaptionBtn.disabled = false;
            regenerateCaptionBtn.textContent = "🔄 Regenerate";
        }
    }
}


// ---------------------------------------------------------------------------
// 10. Reference Benchmark Evaluation Handler
// ---------------------------------------------------------------------------
if (runBenchmarkBtn) {
    runBenchmarkBtn.addEventListener("click", async () => {
        const candidate = resultText.textContent;
        const reference = referenceCaptionInput ? referenceCaptionInput.value.trim() : "";

        if (!candidate) {
            alert("Please generate a caption first before running the benchmark.");
            return;
        }

        if (!reference) {
            alert("Please enter a ground-truth reference caption to compare against.");
            return;
        }

        runBenchmarkBtn.disabled = true;
        runBenchmarkBtn.textContent = "Calculating...";

        try {
            const res = await fetch(EVALUATE_API_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ candidate, reference })
            });

            let resData = null;
            try {
                const text = await res.text();
                resData = text && text.trim() ? JSON.parse(text) : null;
            } catch (e) {
                console.warn("[API Warning] Benchmark response was not JSON:", e);
            }

            if (!res.ok || !resData || !resData.success) {
                throw new Error((resData && resData.message) || `Evaluation failed with HTTP ${res.status}.`);
            }

            const metrics = resData.data ? resData.data.evaluation : resData.evaluation;

            if (metricBleu && metrics.bleu) metricBleu.textContent = `${metrics.bleu.bleu_4}%`;
            if (metricRouge && metrics.rouge) metricRouge.textContent = `${metrics.rouge.rouge_l}%`;
            if (metricMeteor) metricMeteor.textContent = `${metrics.meteor}%`;
            if (metricSimilarity) metricSimilarity.textContent = `${metrics.semantic_similarity}%`;

            if (benchmarkResultsGrid) benchmarkResultsGrid.hidden = false;
        } catch (err) {
            console.error("Benchmark calculation error:", err);
            alert(formatErrorMessage(err));
        } finally {
            runBenchmarkBtn.disabled = false;
            runBenchmarkBtn.textContent = "⚡ Run Benchmark";
        }
    });
}


// ---------------------------------------------------------------------------
// 11. Report Export Handler (TXT & JSON)
// ---------------------------------------------------------------------------
function exportReport(format = "txt") {
    if (!AppState.lastResponseData) return;

    const data = AppState.lastResponseData;
    const currentCaption = resultText.textContent;
    const dateStr = new Date().toISOString();

    if (format === "json") {
        const exportObject = {
            export_timestamp: dateStr,
            selected_caption: currentCaption,
            selected_style: data.style || AppState.currentStyle,
            api_data: data
        };

        const jsonBlob = new Blob([JSON.stringify(exportObject, null, 2)], { type: "application/json" });
        triggerDownload(jsonBlob, `caption_report_${Date.now()}.json`);
    } else {
        let textContent = `=========================================================\n`;
        textContent += `        VISIONCAPTION AI - IMAGE CAPTION REPORT          \n`;
        textContent += `=========================================================\n\n`;
        textContent += `Generated Date : ${new Date().toLocaleString()}\n`;
        textContent += `Style Applied  : ${(data.style || AppState.currentStyle).toUpperCase()}\n`;
        if (data.image_metadata) {
            textContent += `Image Filename : ${data.image_metadata.filename}\n`;
            textContent += `Resolution     : ${data.image_metadata.width} x ${data.image_metadata.height}\n`;
            textContent += `File Size      : ${data.image_metadata.size_kb} KB\n`;
        }
        textContent += `Model          : ${data.model_metadata ? data.model_metadata.model : "Salesforce BLIP"}\n`;
        textContent += `Inference Time : ${data.inference_time_ms} ms\n\n`;
        textContent += `---------------------------------------------------------\n`;
        textContent += `PRIMARY CAPTION:\n`;
        textContent += `"${currentCaption}"\n`;
        textContent += `---------------------------------------------------------\n\n`;

        if (data.semantics) {
            textContent += `SEMANTIC SCENE INTELLIGENCE:\n`;
            textContent += `  - Objects    : ${(data.semantics.objects || []).join(", ")}\n`;
            textContent += `  - Scene      : ${data.semantics.scene || "N/A"}\n`;
            textContent += `  - Activity   : ${data.semantics.activity || "N/A"}\n`;
            textContent += `  - Attributes : ${(data.semantics.attributes || []).join(", ")}\n\n`;
        }

        if (data.quality_evaluation) {
            textContent += `AI QUALITY BENCHMARK:\n`;
            textContent += `  - Composite Score: ${data.quality_evaluation.composite_score}/100\n`;
            textContent += `  - Quality Grade  : ${data.quality_evaluation.grade}\n\n`;
        }

        if (data.captions && data.captions.length > 1) {
            textContent += `ALL GENERATED VARIATIONS:\n`;
            data.captions.forEach((item, i) => {
                textContent += `  ${i + 1}. "${item.caption}" (Confidence: ${item.confidence.score}%, ${item.text_stats.word_count} words)\n`;
            });
            textContent += `\n`;
        }

        textContent += `=========================================================\n`;

        const txtBlob = new Blob([textContent], { type: "text/plain;charset=utf-8" });
        triggerDownload(txtBlob, `caption_report_${Date.now()}.txt`);
    }
}

function triggerDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}


// ---------------------------------------------------------------------------
// 12. Event Listeners & Initialization
// ---------------------------------------------------------------------------
generateButton.addEventListener("click", () => {
    processCaptionGeneration(false);
});

if (regenerateCaptionBtn) {
    regenerateCaptionBtn.addEventListener("click", () => {
        processCaptionGeneration(true);
    });
}

if (exportTxtBtn) exportTxtBtn.addEventListener("click", () => exportReport("txt"));
if (exportJsonBtn) exportJsonBtn.addEventListener("click", () => exportReport("json"));
if (exportPdfBtn) {
    exportPdfBtn.addEventListener("click", () => {
        if (!AppState.resultId) {
            showCaptionError("Please generate a caption first to export the unified PDF report.");
            return;
        }
        window.open(`${API_BASE_URL}/api/report/pdf/${encodeURIComponent(AppState.resultId)}`, "_blank");
    });
}

// ---------------------------------------------------------------------------
// 13. Accessible Tabs & Universal Forensics Renderer
// ---------------------------------------------------------------------------
function activateUniversalTab(selectedTab) {
    universalTabs.forEach((tab, idx) => {
        const isSelected = tab === selectedTab;
        tab.setAttribute("aria-selected", isSelected ? "true" : "false");
        const panel = universalPanels[idx];
        if (panel) {
            if (isSelected) {
                panel.removeAttribute("hidden");
                panel.setAttribute("tabindex", "0");
            } else {
                panel.setAttribute("hidden", "until-found");
                panel.removeAttribute("tabindex");
            }
        }
    });
    selectedTab.scrollIntoView({ block: "nearest", inline: "nearest" });
}

universalTabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => activateUniversalTab(tab));
    tab.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") {
            const next = universalTabs[(idx + 1) % universalTabs.length];
            next.focus();
            activateUniversalTab(next);
        } else if (e.key === "ArrowLeft") {
            const prev = universalTabs[(idx - 1 + universalTabs.length) % universalTabs.length];
            prev.focus();
            activateUniversalTab(prev);
        }
    });
});

universalPanels.forEach((panel, idx) => {
    panel.addEventListener("beforematch", () => {
        if (universalTabs[idx]) activateUniversalTab(universalTabs[idx]);
    });
});

function renderKvRows(container, rows) {
    if (!container) return;
    container.innerHTML = rows.map(([k, v]) => `
        <div class="kv-row">
            <span class="kv-key">${k}</span>
            <span class="kv-val">${v !== undefined && v !== null && v !== "" ? String(v) : "N/A"}</span>
        </div>
    `).join("");
}

function renderForensics(forensics) {
    const forensicsTab = document.getElementById("tab-forensics");
    const metadataTab = document.getElementById("tab-metadata");
    const hasForensics = forensics && Object.keys(forensics).length > 0;

    if (forensicsTab) forensicsTab.disabled = !hasForensics;
    if (metadataTab) metadataTab.disabled = !hasForensics;

    if (!hasForensics) {
        if (forensicScoreVal) forensicScoreVal.textContent = "--";
        if (forensicRiskPill) forensicRiskPill.textContent = "Skipped";
        if (forensicVerdictText) forensicVerdictText.textContent = "Forensic audit was not enabled for this run.";
        if (forensicHeatmapsGrid) forensicHeatmapsGrid.innerHTML = "";
        if (forensicMatrixBody) forensicMatrixBody.innerHTML = "";
        return;
    }

    const score = forensics.authenticity_score ?? 100;
    const risk = forensics.risk_level || "Low Risk";
    if (forensicScoreVal) forensicScoreVal.textContent = score;
    if (forensicScoreBadge) {
        forensicScoreBadge.className = "forensic-score-badge" + (risk.includes("High") ? " risk-high" : risk.includes("Medium") ? " risk-medium" : "");
    }
    if (forensicRiskPill) {
        forensicRiskPill.textContent = risk;
        forensicRiskPill.className = "risk-pill " + (risk.includes("High") ? "high" : risk.includes("Medium") ? "medium" : "low");
    }
    if (forensicVerdictText) forensicVerdictText.textContent = forensics.verdict || "Analysis Complete";
    if (forensicMetaTrust) forensicMetaTrust.textContent = `${forensics.metadata_trust_score ?? 0}%`;
    const totalSec = forensics.processing_statistics?.total_duration_seconds ?? 0;
    if (forensicDuration) forensicDuration.textContent = `${totalSec}s`;

    if (forensicThreatChips) {
        const threats = forensics.threat_categories || ["None Detected"];
        forensicThreatChips.innerHTML = threats.map(t => `<span class="threat-chip">${t}</span>`).join("");
    }

    // Visual Heatmaps
    const vis = forensics.visual_evidence || {};
    const ela = forensics.error_level_analysis || {};
    const cm = forensics.copy_move_forgery || {};
    const sp = forensics.image_splicing || {};
    const obj = forensics.object_face_detection || {};
    const noise = forensics.noise_compression || {};
    const qual = forensics.image_quality || {};
    const ocr = forensics.ocr_extraction || {};
    const syn = forensics.synthetic_detection || {};
    const rev = forensics.reverse_search || {};
    const subDur = forensics.processing_statistics?.subsystem_durations_ms || {};

    if (forensicHeatmapsGrid) {
        const cards = [
            { title: "Error Level Analysis (ELA)", url: vis.ela_url, meta: `Max Delta: ${ela.max_difference ?? 0} · ${ela.suspicious_status || "Clean"}` },
            { title: "Copy-Move Forgery (ORB)", url: vis.copymove_url, meta: `Matched Pairs: ${cm.matched_points_count ?? 0} · ${cm.copy_move_detected ? "Detected" : "Clean"}` },
            { title: "Edge Splicing Heatmap", url: vis.splicing_url, meta: `Regions: ${sp.suspicious_regions_count ?? 0} · ${sp.splicing_detected ? "Detected" : "Clean"}` },
            { title: "Object & Face Geometry", url: vis.objects_url, meta: `Faces: ${obj.faces_detected ?? 0} · Objects: ${obj.total_objects_found ?? 0}` }
        ].filter(c => c.url);

        forensicHeatmapsGrid.innerHTML = cards.map(c => `
            <div class="heatmap-card">
                <img src="${API_BASE_URL}${c.url}" alt="${c.title}" loading="lazy">
                <div class="heatmap-card-body">
                    <div class="heatmap-card-title">${c.title}</div>
                    <div class="heatmap-card-meta">${c.meta}</div>
                </div>
            </div>
        `).join("");
    }

    // Forensic Matrix Table
    if (forensicMatrixBody) {
        const rows = [
            ["Error Level Analysis (ELA)", `Max Delta: ${ela.max_difference ?? 0}, Mean: ${ela.mean_difference ?? 0}`, ela.suspicious_status || "Clean", `${subDur.ela_scan_ms ?? 0} ms`],
            ["Copy-Move Forgery", `Keypoint Pairs: ${cm.matched_points_count ?? 0} (Conf: ${cm.confidence_score ?? 0}%)`, cm.copy_move_detected ? "Cloned" : "Clean", `${subDur.copymove_scan_ms ?? 0} ms`],
            ["Image Splicing", `Suspicious Regions: ${sp.suspicious_regions_count ?? 0} (Conf: ${sp.confidence_score ?? 0}%)`, sp.splicing_detected ? "Spliced" : "Clean", `${subDur.splicing_scan_ms ?? 0} ms`],
            ["Noise & Compression", `Noise StdDev: ${noise.global_noise_level ?? 0} · Double JPEG: ${noise.multiple_compression_detected ? "Yes" : "No"}`, noise.noise_uniformity || "Uniform", `${subDur.noise_scan_ms ?? 0} ms`],
            ["Image Quality", `Sharpness: ${(qual.sharpness_score ?? 0).toFixed(1)}% · Contrast: ${(qual.contrast_level ?? 0).toFixed(1)}%`, qual.overall_quality || "High", `${subDur.quality_scan_ms ?? 0} ms`],
            ["Object & Face Detection", `Faces: ${obj.faces_detected ?? 0}, Contours: ${obj.total_objects_found ?? 0}`, "Completed", `${subDur.objects_scan_ms ?? 0} ms`],
            ["OCR Text Extraction", `Words: ${ocr.word_count ?? 0}`, (ocr.word_count ?? 0) > 0 ? "Extracted" : "No Text", `${subDur.ocr_scan_ms ?? 0} ms`],
            ["AI Synthetic Detection", syn.synthetic_probability != null ? `AI Prob: ${syn.synthetic_probability}%` : (syn.error || "API Key Not Set"), syn.is_ai_generated ? "AI Generated" : "Natural / Unverified", `${subDur.synthetic_scan_ms ?? 0} ms`],
            ["Reverse Image Search", rev.visual_matches_count != null ? `Matches: ${rev.visual_matches_count}` : (rev.error || "API Key Not Set"), rev.copyright_risk || "No Risk", `${subDur.reverse_search_ms ?? 0} ms`]
        ];
        forensicMatrixBody.innerHTML = rows.map(([mod, meas, st, lat]) => `
            <tr>
                <th>${mod}</th>
                <td>${meas}</td>
                <td>${st}</td>
                <td>${lat}</td>
            </tr>
        `).join("");
    }

    // Fingerprints, EXIF, Quality, External & OCR
    const fp = forensics.fingerprints || {};
    renderKvRows(forensicHashesList, [
        ["SHA-256", fp.sha256 ? `${fp.sha256.slice(0, 24)}...` : "N/A"],
        ["pHash", fp.phash],
        ["dHash", fp.dhash],
        ["aHash", fp.ahash]
    ]);

    const ex = forensics.metadata_extraction || {};
    renderKvRows(forensicExifList, [
        ["Manufacturer", ex.device_manufacturer],
        ["Camera Model", ex.camera_model],
        ["Date Captured", ex.date_captured],
        ["Editing Software", ex.editing_software],
        ["GPS Location", ex.gps_location]
    ]);

    renderKvRows(forensicQualityList, [
        ["Overall Quality", qual.overall_quality],
        ["Sharpness", qual.sharpness_score != null ? `${Number(qual.sharpness_score).toFixed(1)}%` : "N/A"],
        ["Contrast", qual.contrast_level != null ? `${Number(qual.contrast_level).toFixed(1)}%` : "N/A"],
        ["Brightness", qual.brightness_level != null ? `${Number(qual.brightness_level).toFixed(1)}` : "N/A"]
    ]);

    renderKvRows(forensicExternalList, [
        ["AI Generated", syn.is_ai_generated ? "Yes" : "No / Unverified"],
        ["AI Probability", syn.synthetic_probability != null ? `${syn.synthetic_probability}%` : (syn.error || "Requires HIVE_API_KEY")],
        ["Reverse Matches", rev.visual_matches_count ?? rev.matches_found ?? 0],
        ["Copyright Risk", rev.copyright_risk || (rev.error ? "Requires SerpApi/Cloudinary" : "No Risk")]
    ]);

    const imgSrc = forensics.image_source || {};
    if (forensicSourceList) {
        const rawUrl = imgSrc.url || "";
        const fullUrl = rawUrl.startsWith("/") ? `${API_BASE_URL}${rawUrl}` : rawUrl;
        const urlHtml = fullUrl
            ? `<a href="${fullUrl}" target="_blank" rel="noopener noreferrer" style="color:#2563eb;text-decoration:underline;">${fullUrl}</a>`
            : "N/A";
        forensicSourceList.innerHTML = `
            <div class="kv-row"><span class="kv-key">Source</span><span class="kv-val">${imgSrc.source || "Local Upload"}</span></div>
            <div class="kv-row"><span class="kv-key">Image URL</span><span class="kv-val">${urlHtml}</span></div>
            <div class="kv-row"><span class="kv-key">Match Title</span><span class="kv-val">${imgSrc.title || "N/A"}</span></div>
            <div class="kv-row"><span class="kv-key">Lookup Status</span><span class="kv-val">${imgSrc.status || "Completed"}</span></div>
        `;
    }
    if (forensicTopMatches) {
        const matches = imgSrc.top_matches || [];
        forensicTopMatches.innerHTML = matches.length > 0
            ? `<div style="font-size:12px;font-weight:700;margin-bottom:6px;color:#0f172a;">Top Web Visual Matches:</div>` +
              matches.map(m => `
                <div style="font-size:12px;padding:4px 0;border-bottom:1px dashed #e2e8f0;">
                    <strong>${m.source || "Web"}</strong>: 
                    <a href="${m.url}" target="_blank" rel="noopener noreferrer" style="color:#2563eb;">${m.title || m.url}</a>
                </div>
              `).join("")
            : "";
    }

    if (forensicOcrBox) {
        forensicOcrBox.textContent = ocr.text_extracted && ocr.text_extracted.trim()
            ? ocr.text_extracted
            : "No embedded text detected in this image.";
    }
}

if (copyCaptionBtn) {
    copyCaptionBtn.addEventListener("click", async () => {
        const textToCopy = resultText.textContent;
        if (!textToCopy) return;

        try {
            await navigator.clipboard.writeText(textToCopy);
            copyCaptionBtn.textContent = "Copied! ✓";
            copyCaptionBtn.classList.add("copied");
            setTimeout(() => {
                copyCaptionBtn.textContent = "📋 Copy Caption";
                copyCaptionBtn.classList.remove("copied");
            }, 2000);
        } catch (err) {
            const textArea = document.createElement("textarea");
            textArea.value = textToCopy;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand("copy");
            document.body.removeChild(textArea);

            copyCaptionBtn.textContent = "Copied! ✓";
            copyCaptionBtn.classList.add("copied");
            setTimeout(() => {
                copyCaptionBtn.textContent = "📋 Copy Caption";
                copyCaptionBtn.classList.remove("copied");
            }, 2000);
        }
    });
}

imageFileInput.addEventListener("change", () => {
    resetCaptionUI();
});

if (removeButton) {
    removeButton.addEventListener("click", () => {
        resetCaptionUI();
    });
}

console.log("Frontend <-> Backend Integration Engine (v1.0.0) ready.");