// ─── Scan Page: File Upload + Camera Capture ─────────────────

let cameraStream = null;
let capturedImage = null;

// ─── File Upload ─────────────────────────────────────────────
function initFileUpload() {
  const dropZone = document.getElementById('upload-zone');
  const fileInput = document.getElementById('file-input');
  const imgPreview = document.getElementById('img-preview');
  const previewSection = document.getElementById('preview-section');
  const uploadTab = document.getElementById('tab-upload');
  const cameraTab = document.getElementById('tab-camera');
  const uploadPanel = document.getElementById('panel-upload');
  const cameraPanel = document.getElementById('panel-camera');

  if (!dropZone) return;

  // Tab switching
  uploadTab?.addEventListener('click', () => switchTab('upload'));
  cameraTab?.addEventListener('click', () => switchTab('camera'));

  function switchTab(tab) {
    uploadTab?.classList.toggle('active', tab === 'upload');
    cameraTab?.classList.toggle('active', tab === 'camera');
    if (uploadPanel) uploadPanel.style.display = tab === 'upload' ? 'block' : 'none';
    if (cameraPanel) cameraPanel.style.display = tab === 'camera' ? 'block' : 'none';
    if (tab === 'camera') startCamera();
    else stopCamera();
  }

  // Drag & drop
  ['dragenter', 'dragover'].forEach(e => dropZone.addEventListener(e, evt => {
    evt.preventDefault(); dropZone.classList.add('dragging');
  }));
  ['dragleave', 'drop'].forEach(e => dropZone.addEventListener(e, () => dropZone.classList.remove('dragging')));
  dropZone.addEventListener('drop', evt => {
    evt.preventDefault();
    const file = evt.dataTransfer.files[0];
    if (file) handleFile(file);
  });

  fileInput?.addEventListener('change', () => {
    if (fileInput.files[0]) handleFile(fileInput.files[0]);
  });

  function handleFile(file) {
    const allowed = ['image/png', 'image/jpeg', 'image/jpg', 'image/webp'];
    if (!allowed.includes(file.type)) {
      showToast('Please upload PNG, JPG, or WEBP only.', 'danger');
      return;
    }
    if (file.size > 16 * 1024 * 1024) {
      showToast('File too large. Maximum 16MB.', 'danger');
      return;
    }
    const reader = new FileReader();
    reader.onload = e => {
      if (imgPreview) { imgPreview.src = e.target.result; imgPreview.classList.add('visible'); }
      if (previewSection) previewSection.style.display = 'block';
    };
    reader.readAsDataURL(file);
    // Update file input
    const dt = new DataTransfer();
    dt.items.add(file);
    if (fileInput) fileInput.files = dt.files;
    capturedImage = null;
    const camInput = document.getElementById('camera-image-input');
    if (camInput) camInput.value = '';
  }
}

// ─── Camera ──────────────────────────────────────────────────
async function startCamera() {
  const video = document.getElementById('camera-video');
  const captureBtn = document.getElementById('btn-capture');
  if (!video) return;

  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'environment', width: { ideal: 640 }, height: { ideal: 480 } }
    });
    video.srcObject = cameraStream;
    video.style.display = 'block';
    if (captureBtn) captureBtn.style.display = 'inline-flex';
  } catch (err) {
    showToast('Camera access denied or unavailable.', 'warning');
    console.warn('Camera error:', err);
  }
}

function stopCamera() {
  if (cameraStream) {
    cameraStream.getTracks().forEach(t => t.stop());
    cameraStream = null;
  }
  const video = document.getElementById('camera-video');
  if (video) video.style.display = 'none';
}

function capturePhoto() {
  const video = document.getElementById('camera-video');
  const canvas = document.getElementById('camera-canvas');
  const preview = document.getElementById('camera-capture-preview');
  const camInput = document.getElementById('camera-image-input');
  const fileInput = document.getElementById('file-input');
  const previewSection = document.getElementById('preview-section');

  if (!video || !canvas) return;

  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext('2d').drawImage(video, 0, 0);

  const dataUrl = canvas.toDataURL('image/jpeg', 0.85);
  capturedImage = dataUrl;

  if (camInput) camInput.value = dataUrl;
  if (fileInput) fileInput.value = '';  // clear file input
  if (preview) { preview.src = dataUrl; preview.style.display = 'block'; }
  if (previewSection) previewSection.style.display = 'block';

  showToast('Photo captured!', 'success');
  stopCamera();
  document.getElementById('camera-video').style.display = 'none';
}

// ─── Form Submission ─────────────────────────────────────────
function initScanForm() {
  const form = document.getElementById('scan-form');
  const loadingOverlay = document.getElementById('loading-overlay');
  if (!form) return;

  form.addEventListener('submit', e => {
    const fileInput = document.getElementById('file-input');
    const camInput = document.getElementById('camera-image-input');
    const hasFile = fileInput && fileInput.files.length > 0;
    const hasCam = camInput && camInput.value.length > 0;

    if (!hasFile && !hasCam) {
      e.preventDefault();
      showToast('Please upload an image or capture one with your camera.', 'warning');
      return;
    }
    if (loadingOverlay) loadingOverlay.classList.add('active');
  });
}

// ─── Confidence Bars Animation ───────────────────────────────
function animateBars() {
  document.querySelectorAll('.conf-bar-fill[data-width]').forEach(bar => {
    const target = parseFloat(bar.dataset.width);
    setTimeout(() => { bar.style.width = target + '%'; }, 200);
  });
}

document.addEventListener('DOMContentLoaded', () => {
  initFileUpload();
  initScanForm();
  animateBars();
});

window.capturePhoto = capturePhoto;
window.startCamera = startCamera;
window.stopCamera = stopCamera;
