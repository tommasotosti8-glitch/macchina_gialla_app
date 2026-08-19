const cameraInput = document.getElementById('camera-input');
const canvas = document.getElementById('photo-canvas');
const ctx = canvas.getContext('2d');
const resultBox = document.getElementById('result-box');

let currentImageFile = null;

cameraInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;
    currentImageFile = file;

    const img = new Image();
    img.onload = () => {
        canvas.width = img.width;
        canvas.height = img.height;
        ctx.drawImage(img, 0, 0);
        resultBox.className = '';
        resultBox.innerText = 'Tocca il punto della macchina sulla foto!';
    };
    img.src = URL.createObjectURL(file);
});

canvas.addEventListener('click', async (e) => {
    if (!currentImageFile) return;

    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;

    const x = Math.round((e.clientX - rect.left) * scaleX);
    const y = Math.round((e.clientY - rect.top) * scaleY);

    // Disegna un mirino dove l'utente ha toccato
    const img = new Image();
    img.onload = () => {
        ctx.drawImage(img, 0, 0);
        ctx.beginPath();
        ctx.arc(x, y, 15, 0, 2 * Math.PI);
        ctx.lineWidth = 5;
        ctx.strokeStyle = 'red';
        ctx.stroke();
    };
    img.src = URL.createObjectURL(currentImageFile);

    resultBox.className = 'result';
    resultBox.innerText = 'Analisi in corso...';

    // Invia i dati al backend
    const formData = new FormData();
    formData.append('file', currentImageFile);
    formData.append('x', x);
    formData.append('y', y);

    try {
        const response = await fetch('/predict', { method: 'POST', body: formData });
        const data = await response.json();

        if (response.ok) {
            resultBox.className = 'result ' + (data.is_yellow ? 'success' : 'danger');
            resultBox.innerText = `${data.message}\n(H:${data.hue}, S: ${data.saturation}, Score:${data.score})`;
        } else {
            resultBox.className = 'result danger';
            resultBox.innerText = 'Errore: ' + data.detail;
        }
    } catch (err) {
        resultBox.className = 'result danger';
        resultBox.innerText = 'Errore di connessione al server.';
    }
});