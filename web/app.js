const API_URL = 'http://localhost:5000/api';

// State
let userPhotos = {
    front: null,
    side: null,
    back: null
};

let clothingImages = {
    shirt: null,
    pants: null,
    shoes: null,
    // Accessories
    bag: null,
    watch: null,
    hat: null,
    sunglasses: null
};

// ===========================================
// FILE UPLOAD HELPERS
// ===========================================

function fileToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = reject;
        reader.readAsDataURL(file);
    });
}

function setLoading(isLoading) {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.hidden = !isLoading;
        overlay.style.display = isLoading ? 'flex' : 'none';
    }
    const btn = document.getElementById('generate-btn');
    if (btn) btn.disabled = isLoading;
}

// ===========================================
// DRAG AND DROP
// ===========================================

function setupDragDrop(element, onFileDrop) {
    element.addEventListener('dragover', (e) => {
        e.preventDefault();
        element.classList.add('drag-over');
    });

    element.addEventListener('dragleave', () => {
        element.classList.remove('drag-over');
    });

    element.addEventListener('drop', async (e) => {
        e.preventDefault();
        element.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            await onFileDrop(file);
        }
    });
}

// ===========================================
// USER PHOTOS UPLOAD
// ===========================================

['front', 'side', 'back'].forEach(view => {
    const uploadBox = document.getElementById(`${view}-upload-box`);
    const input = document.getElementById(`user-photo-${view}`);
    const preview = document.getElementById(`${view}-preview`);
    const icon = uploadBox.querySelector('.upload-content');

    async function handlePhotoUpload(file) {
        const base64 = await fileToBase64(file);
        userPhotos[view] = base64;

        preview.src = base64;
        preview.hidden = false;
        if (icon) icon.hidden = true;

        // Visual feedback
        uploadBox.style.borderColor = '#22c55e';
    }

    uploadBox.addEventListener('click', () => input.click());

    input.addEventListener('change', async (e) => {
        if (e.target.files[0]) {
            await handlePhotoUpload(e.target.files[0]);
        }
    });

    setupDragDrop(uploadBox, handlePhotoUpload);
});

// ===========================================
// CLOTHING UPLOADS
// ===========================================

async function preprocessImage(base64) {
    // We can skip advanced preprocessing if not needed, 
    // but keeping it simple for now as per previous logic which removed bg.
    // However, user said "just change clothes", so maybe we don't need REMBG for CLOTHES?
    // Let's keep existing logic to be safe, it just cleans the clothing image.
    try {
        const response = await fetch(`${API_URL}/preprocess-clothing`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: base64 })
        });
        const data = await response.json();
        if (data.error) throw new Error(data.error);
        return data.preprocessed_image;
    } catch (e) {
        console.warn("Preprocessing failed, using original", e);
        return base64;
    }
}

['shirt', 'pants', 'shoes', 'bag', 'watch', 'hat', 'sunglasses'].forEach(type => {
    const uploadBox = document.getElementById(`${type}-upload`);
    const input = document.getElementById(`${type}-input`);
    const preview = document.getElementById(`${type}-preview`);
    const icon = uploadBox.querySelector('i');

    async function handleClothingUpload(file) {
        const base64 = await fileToBase64(file);
        preview.src = base64;
        preview.hidden = false;
        if (icon) icon.hidden = true;

        uploadBox.classList.add('processing');
        try {
            // Process clothing to remove BG for better AI understanding
            clothingImages[type] = await preprocessImage(base64);
            uploadBox.classList.remove('processing');
            uploadBox.classList.add('success');
        } catch (err) {
            uploadBox.classList.remove('processing');
            clothingImages[type] = base64; // Fallback
        }
    }

    uploadBox.addEventListener('click', () => input.click());
    input.addEventListener('change', async (e) => {
        if (e.target.files[0]) {
            await handleClothingUpload(e.target.files[0]);
        }
    });
    setupDragDrop(uploadBox, handleClothingUpload);
});

// ===========================================
// GENERATE LOOKS
// ===========================================

document.getElementById('generate-btn').addEventListener('click', async () => {
    // Validate inputs
    const hasAtLeastOnePhoto = userPhotos.front || userPhotos.side || userPhotos.back;
    if (!hasAtLeastOnePhoto) {
        alert('Please upload at least one photo (Front, Side, or Back).');
        return;
    }

    if (!clothingImages.shirt && !clothingImages.pants && !clothingImages.shoes) {
        alert('Please upload at least one clothing item.');
        return;
    }

    setLoading(true);
    const resultsGrid = document.getElementById('results-grid');

    // Show loading state in results area
    resultsGrid.innerHTML = `
        <div class="result-placeholder">
            <div class="loading-overlay" style="display: flex;">
                <div class="spinner"></div>
                <span>Generating your looks...<br><small style="opacity: 0.7;">This may take 10-20 seconds</small></span>
            </div>
        </div>
    `;

    try {
        // Transform frontend format to backend API format
        const apiClothingImages = {};

        // Map shirt to upper_body
        if (clothingImages.shirt) {
            apiClothingImages.upper_body = clothingImages.shirt;
        }

        // Map pants to lower_body
        if (clothingImages.pants) {
            apiClothingImages.lower_body = clothingImages.pants;
        }

        // Combine all accessories into one field (or send separately based on backend needs)
        // For now, we'll send the first available accessory
        const accessories = [
            clothingImages.bag,
            clothingImages.watch,
            clothingImages.hat,
            clothingImages.sunglasses
        ].filter(Boolean);

        if (accessories.length > 0) {
            // For now, send first accessory (backend can be extended to handle multiple)
            apiClothingImages.accessories = accessories[0];

            // Show notification
            if (accessories.length > 1) {
                console.log(`📝 Note: Multiple accessories uploaded. Currently using the first one. Backend can be extended for multiple accessories.`);
            }
        }

        // Check for smart defaults
        const hasUpper = !!apiClothingImages.upper_body;
        const hasLower = !!apiClothingImages.lower_body;

        if (hasUpper && !hasLower) {
            resultsGrid.innerHTML = `
                <div class="result-placeholder">
                    <div class="loading-overlay" style="display: flex;">
                        <div class="spinner"></div>
                        <span>Generating your looks...<br><small style="opacity: 0.9; color: #fbbf24;">🎨 Smart Default: Adding black pants</small></span>
                    </div>
                </div>
            `;
        } else if (hasLower && !hasUpper) {
            resultsGrid.innerHTML = `
                <div class="result-placeholder">
                    <div class="loading-overlay" style="display: flex;">
                        <div class="spinner"></div>
                        <span>Generating your looks...<br><small style="opacity: 0.9; color: #fbbf24;">🎨 Smart Default: Adding white t-shirt</small></span>
                    </div>
                </div>
            `;
        }

        const response = await fetch(`${API_URL}/generate-model`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_photos: userPhotos,
                clothing_images: apiClothingImages
            })
        });

        const data = await response.json();
        if (data.error) throw new Error(data.error);

        // Render results
        resultsGrid.innerHTML = '';

        const views = ['front', 'side', 'back'];
        let hasResults = false;

        views.forEach(view => {
            if (data.generated_images && data.generated_images[view]) {
                hasResults = true;
                const imgData = data.generated_images[view];

                const div = document.createElement('div');
                div.className = 'result-item';
                div.innerHTML = `
                    <a href="${imgData}" download="kombin_${view}.jpg" class="download-btn" title="Download">
                        <i class="fa-solid fa-download"></i>
                    </a>
                    <img src="${imgData}" alt="${view} view">
                    <span>${view.charAt(0).toUpperCase() + view.slice(1)} View</span>
                `;
                resultsGrid.appendChild(div);
            }
        });

        if (!hasResults) {
            resultsGrid.innerHTML = '<div class="result-placeholder">No images generated.</div>';
        }

    } catch (error) {
        alert('Error: ' + error.message);
        resultsGrid.innerHTML = `
            <div class="result-placeholder">
                <div class="placeholder-text" style="color: #ef4444;"> Error: ${error.message}</div>
            </div>
        `;
    } finally {
        setLoading(false);
    }
});

console.log('App loaded. API:', API_URL);
