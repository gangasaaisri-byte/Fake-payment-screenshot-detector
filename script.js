const form = document.getElementById("uploadForm");
const fileInput = document.getElementById("screenshot");
const preview = document.getElementById("preview");
const result = document.getElementById("result");
const button = document.getElementById("submitBtn");

fileInput.addEventListener("change", function () {
    preview.innerHTML = "";

    const file = fileInput.files[0];

    if (file) {
        const image = document.createElement("img");
        image.src = URL.createObjectURL(file);
        image.style.maxWidth = "250px";
        image.style.marginTop = "15px";
        preview.appendChild(image);
    }
});

form.addEventListener("submit", async function (e) {
    e.preventDefault();

    const file = fileInput.files[0];

    if (!file) {
        result.textContent = "Please select an image.";
        return;
    }

    const formData = new FormData();
    formData.append("screenshot", file);

    button.disabled = true;
    button.textContent = "Analyzing...";
    result.innerHTML = "Please wait...";

    try {
        const response = await fetch("/", {
            method: "POST",
            body: formData
        });

        const html = await response.text();
        const doc = new DOMParser().parseFromString(html, "text/html");
        const serverResult = doc.querySelector("#result");

        if (!response.ok || !serverResult) {
            throw new Error("Server response error");
        }

        result.innerHTML = serverResult.innerHTML;

    } catch (error) {
        result.textContent = "Analysis failed. Check Flask terminal.";
    } finally {
        button.disabled = false;
        button.textContent = "Analyze Screenshot";
    }
});