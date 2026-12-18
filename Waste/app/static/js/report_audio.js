(function () {
    'use strict';

    const audioInput = document.getElementById('id_audio');
    const startBtn = document.getElementById('audioStart');
    const stopBtn = document.getElementById('audioStop');
    const removeBtn = document.getElementById('audioRemove');
    const statusText = document.getElementById('audioStatus');
    const audioPreview = document.getElementById('audioPreview');

    let mediaRecorder = null;
    let audioChunks = [];
    let recordingStartTime = null;
    let timerInterval = null;
    const MAX_DURATION = 60; // seconds

    // Check if browser supports audio recording
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        startBtn.disabled = true;
        statusText.textContent = 'Audio recording is not supported in your browser.';
        statusText.classList.add('text-warning');
        return;
    }

    // Start recording
    startBtn.addEventListener('click', async function () {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                } 
            });

            // Determine supported MIME type
            let mimeType = 'audio/webm';
            if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
                mimeType = 'audio/webm;codecs=opus';
            } else if (MediaRecorder.isTypeSupported('audio/ogg;codecs=opus')) {
                mimeType = 'audio/ogg;codecs=opus';
            } else if (MediaRecorder.isTypeSupported('audio/mp4')) {
                mimeType = 'audio/mp4';
            }

            mediaRecorder = new MediaRecorder(stream, { mimeType });
            audioChunks = [];

            mediaRecorder.addEventListener('dataavailable', function (event) {
                if (event.data.size > 0) {
                    audioChunks.push(event.data);
                }
            });

            mediaRecorder.addEventListener('stop', function () {
                // Stop all tracks
                stream.getTracks().forEach(track => track.stop());

                // Create audio blob
                const audioBlob = new Blob(audioChunks, { type: mimeType });
                
                // Create a File object from the blob
                const audioFile = new File(
                    [audioBlob], 
                    `recording_${Date.now()}.${mimeType.includes('webm') ? 'webm' : 'ogg'}`,
                    { type: mimeType }
                );

                // Create a DataTransfer object to set files on input
                const dataTransfer = new DataTransfer();
                dataTransfer.items.add(audioFile);
                audioInput.files = dataTransfer.files;

                // Show preview
                const audioURL = URL.createObjectURL(audioBlob);
                audioPreview.src = audioURL;
                audioPreview.hidden = false;

                // Update status
                statusText.textContent = 'Recording saved. You can play it below.';
                statusText.classList.remove('text-danger', 'text-warning');
                statusText.classList.add('text-success');

                // Enable remove button
                removeBtn.disabled = false;

                // Clear timer
                if (timerInterval) {
                    clearInterval(timerInterval);
                    timerInterval = null;
                }
            });

            mediaRecorder.start();
            recordingStartTime = Date.now();

            // Update UI
            startBtn.disabled = true;
            stopBtn.disabled = false;
            removeBtn.disabled = true;
            statusText.textContent = 'Recording... 0s';
            statusText.classList.remove('text-success', 'text-danger', 'text-warning');
            statusText.classList.add('text-primary');

            // Start timer
            timerInterval = setInterval(function () {
                const elapsed = Math.floor((Date.now() - recordingStartTime) / 1000);
                statusText.textContent = `Recording... ${elapsed}s`;

                // Auto-stop at max duration
                if (elapsed >= MAX_DURATION) {
                    stopBtn.click();
                }
            }, 100);

        } catch (error) {
            console.error('Error accessing microphone:', error);
            
            let errorMessage = 'Unable to access microphone. ';
            if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
                errorMessage += 'Please allow microphone access in your browser settings.';
            } else if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
                errorMessage += 'No microphone found on your device.';
            } else {
                errorMessage += 'Please check your microphone settings.';
            }

            statusText.textContent = errorMessage;
            statusText.classList.add('text-danger');
            statusText.classList.remove('text-success', 'text-primary', 'text-warning');
        }
    });

    // Stop recording
    stopBtn.addEventListener('click', function () {
        if (mediaRecorder && mediaRecorder.state === 'recording') {
            mediaRecorder.stop();
            
            // Update UI
            startBtn.disabled = false;
            stopBtn.disabled = true;
        }
    });

    // Remove audio
    removeBtn.addEventListener('click', function () {
        // Clear input
        audioInput.value = '';
        
        // Clear preview
        audioPreview.src = '';
        audioPreview.hidden = true;
        
        // Reset status
        statusText.textContent = '';
        statusText.classList.remove('text-success', 'text-danger', 'text-primary', 'text-warning');
        
        // Update buttons
        removeBtn.disabled = true;
        startBtn.disabled = false;
        
        // Clear chunks
        audioChunks = [];
    });

    // Handle manual file upload
    audioInput.addEventListener('change', function () {
        if (this.files && this.files[0]) {
            // Show preview for uploaded file
            const audioURL = URL.createObjectURL(this.files[0]);
            audioPreview.src = audioURL;
            audioPreview.hidden = false;
            
            statusText.textContent = 'Audio file selected: ' + this.files[0].name;
            statusText.classList.remove('text-danger', 'text-warning', 'text-primary');
            statusText.classList.add('text-success');
            
            removeBtn.disabled = false;
        } else {
            audioPreview.src = '';
            audioPreview.hidden = true;
            statusText.textContent = '';
            removeBtn.disabled = true;
        }
    });

})();
