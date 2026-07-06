const uploadForm = document.getElementById(
  "uploadForm"
);

const mediaInput = document.getElementById(
  "mediaInput"
);

const selectedFile = document.getElementById(
  "selectedFile"
);

const processButton = document.getElementById(
  "processButton"
);

const processingStatus = document.getElementById(
  "processingStatus"
);

const errorMessage = document.getElementById(
  "errorMessage"
);

const resultSection = document.getElementById(
  "resultSection"
);

const resultHeading = document.getElementById(
  "resultHeading"
);

const countLabel = document.getElementById(
  "countLabel"
);

const sheepCount = document.getElementById(
  "sheepCount"
);

const averageConfidence = document.getElementById(
  "averageConfidence"
);

const processingTime = document.getElementById(
  "processingTime"
);

const resultImage = document.getElementById(
  "resultImage"
);

const resultVideo = document.getElementById(
  "resultVideo"
);

const historyBody = document.getElementById(
  "historyBody"
);

const refreshHistoryButton = document.getElementById(
  "refreshHistoryButton"
);


function showError(message) {
  errorMessage.textContent = message;
  errorMessage.classList.remove("hidden");
}


function clearError() {
  errorMessage.textContent = "";
  errorMessage.classList.add("hidden");
}


function setProcessingState(isProcessing) {
  processButton.disabled = isProcessing;

  processButton.textContent = isProcessing
    ? "Processing media..."
    : "Detect and count sheep";

  if (isProcessing) {
    processingStatus.textContent =
      "The neural network is processing the selected file. Please wait...";

    processingStatus.classList.remove("hidden");
  } else {
    processingStatus.classList.add("hidden");
  }
}


function getMediaType(file) {
  const extension = file.name
    .split(".")
    .pop()
    .toLowerCase();

  return extension === "mp4"
    ? "video"
    : "image";
}


function formatConfidence(value) {
  return `${(value * 100).toFixed(2)} %`;
}


function formatDuration(value) {
  return `${Number(value).toFixed(3)} s`;
}


function formatDate(value) {
  if (!value) {
    return "—";
  }

  return value.replace("T", " ");
}


function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}


function renderHistory(historyItems) {
  if (historyItems.length === 0) {
    historyBody.innerHTML = `
      <tr>
        <td colspan="7">
          No processing operations have been recorded yet.
        </td>
      </tr>
    `;

    return;
  }

  historyBody.innerHTML = historyItems
    .map((item) => {
      const mediaType = item.media_type || "image";

      return `
        <tr>
          <td>${item.id}</td>
          <td>${escapeHtml(mediaType)}</td>
          <td>${escapeHtml(item.original_filename)}</td>
          <td>${item.sheep_count}</td>
          <td>${formatConfidence(item.average_confidence)}</td>
          <td>${formatDuration(item.processing_time_seconds)}</td>
          <td>${formatDate(item.created_at)}</td>
        </tr>
      `;
    })
    .join("");
}


async function loadHistory() {
  refreshHistoryButton.disabled = true;
  refreshHistoryButton.textContent = "Loading...";

  try {
    const response = await fetch("/api/history");

    if (!response.ok) {
      throw new Error(
        "Could not load processing history."
      );
    }

    const historyItems = await response.json();
    renderHistory(historyItems);
  } catch (error) {
    historyBody.innerHTML = `
      <tr>
        <td colspan="7">
          Error while loading history.
        </td>
      </tr>
    `;
  } finally {
    refreshHistoryButton.disabled = false;
    refreshHistoryButton.textContent = "Refresh history";
  }
}


mediaInput.addEventListener("change", () => {
  clearError();

  const [file] = mediaInput.files;

  if (!file) {
    selectedFile.classList.add("hidden");
    return;
  }

  const mediaType = getMediaType(file);

  selectedFile.textContent =
    `Selected ${mediaType}: ${file.name} ` +
    `(${Math.round(file.size / 1024)} KB)`;

  selectedFile.classList.remove("hidden");
});


uploadForm.addEventListener(
  "submit",
  async (event) => {
    event.preventDefault();
    clearError();

    const [file] = mediaInput.files;

    if (!file) {
      showError(
        "Select an image or MP4 video before processing."
      );

      return;
    }

    const mediaType = getMediaType(file);

    const formData = new FormData();

    if (mediaType === "video") {
      formData.append("video", file);
    } else {
      formData.append("image", file);
    }

    const endpoint =
      mediaType === "video"
        ? "/api/process/video"
        : "/api/process/image";

    setProcessingState(true);

    try {
      const response = await fetch(
        endpoint,
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Media processing failed."
        );
      }

      const resultUrl =
        `${data.result_url}?timestamp=${Date.now()}`;

      if (mediaType === "video") {
        resultHeading.textContent =
          "Processed video";

        countLabel.textContent =
          "Maximum sheep count";

        sheepCount.textContent =
          data.max_sheep_count;

        resultImage.classList.add("hidden");

        resultVideo.src = resultUrl;
        resultVideo.classList.remove("hidden");
        resultVideo.load();
      } else {
        resultHeading.textContent =
          "Processed image";

        countLabel.textContent =
          "Detected sheep";

        sheepCount.textContent =
          data.sheep_count;

        resultVideo.pause();
        resultVideo.removeAttribute("src");
        resultVideo.load();
        resultVideo.classList.add("hidden");

        resultImage.src = resultUrl;
        resultImage.classList.remove("hidden");
      }

      averageConfidence.textContent =
        formatConfidence(
          data.average_confidence
        );

      processingTime.textContent =
        formatDuration(
          data.processing_time_seconds
        );

      resultSection.classList.remove("hidden");

      resultSection.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });

      await loadHistory();
    } catch (error) {
      showError(error.message);
    } finally {
      setProcessingState(false);
    }
  }
);


refreshHistoryButton.addEventListener(
  "click",
  loadHistory
);


loadHistory();