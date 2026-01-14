/**
 * Gaze Tracking Pointer System for Meta Quest 3/Pro
 * Enables hands-free browser control using head/eye tracking
 * Similar to Spaceframe but with enhanced features
 */

(function() {
    'use strict';

    class GazeTracker {
        constructor(config = {}) {
            this.config = {
                enabled: true,
                pointerSize: config.pointerSize || 20,
                pointerColor: config.pointerColor || '#00ff00',
                pointerOpacity: config.pointerOpacity || 0.8,
                dwellTime: config.dwellTime || 1500, // ms
                dwellClickEnabled: config.dwellClickEnabled || false,
                smoothing: config.smoothing || 0.3,
                gazeScrollZone: config.gazeScrollZone || 100, // pixels from top/bottom
                gazeScrollSpeed: config.gazeScrollSpeed || 5,
                smartZoomEnabled: config.smartZoomEnabled || true,
                smartZoomThreshold: config.smartZoomThreshold || 40, // min element size in pixels
                elementPredictionRadius: config.elementPredictionRadius || 150,
                showGazeHistory: config.showGazeHistory || false,
                historyDuration: config.historyDuration || 2000,
                ...config
            };

            // State
            this.isActive = false;
            this.xrSession = null;
            this.xrRefSpace = null;
            this.gazeX = 0;
            this.gazeY = 0;
            this.smoothedGazeX = 0;
            this.smoothedGazeY = 0;
            this.currentElement = null;
            this.dwellStartTime = null;
            this.gazeHistory = [];

            // UI Elements
            this.pointer = null;
            this.dwellIndicator = null;
            this.gazeHistoryCanvas = null;

            // Event listeners
            this.keyboardHandler = this.handleKeyboard.bind(this);
            this.rafId = null;

            this.init();
        }

        init() {
            // Create pointer UI
            this.createPointerUI();

            // Check for WebXR support
            if ('xr' in navigator) {
                this.checkXRSupport();
            } else {
                console.log('GazeTracker: WebXR not supported, using mouse fallback');
                this.initMouseFallback();
            }

            // Keyboard shortcuts
            document.addEventListener('keydown', this.keyboardHandler);

            // Expose API to window
            window.gazeTracker = this;
        }

        async checkXRSupport() {
            try {
                const supported = await navigator.xr.isSessionSupported('immersive-vr');
                if (supported) {
                    console.log('GazeTracker: VR supported, ready for gaze tracking');
                    // Don't auto-start, wait for user request
                } else {
                    console.log('GazeTracker: VR not supported, using mouse fallback');
                    this.initMouseFallback();
                }
            } catch (error) {
                console.error('GazeTracker: Error checking XR support:', error);
                this.initMouseFallback();
            }
        }

        createPointerUI() {
            // Main pointer
            this.pointer = document.createElement('div');
            this.pointer.id = 'gaze-pointer';
            this.pointer.style.cssText = `
                position: fixed;
                width: ${this.config.pointerSize}px;
                height: ${this.config.pointerSize}px;
                border: 3px solid ${this.config.pointerColor};
                border-radius: 50%;
                pointer-events: none;
                z-index: 999999;
                display: none;
                opacity: ${this.config.pointerOpacity};
                transition: transform 0.1s ease-out, border-color 0.2s;
                box-shadow: 0 0 10px ${this.config.pointerColor};
            `;
            document.body.appendChild(this.pointer);

            // Dwell indicator (circular progress)
            this.dwellIndicator = document.createElement('div');
            this.dwellIndicator.id = 'gaze-dwell-indicator';
            this.dwellIndicator.innerHTML = `
                <svg width="${this.config.pointerSize * 2}" height="${this.config.pointerSize * 2}" style="position: absolute; top: -${this.config.pointerSize / 2}px; left: -${this.config.pointerSize / 2}px;">
                    <circle cx="${this.config.pointerSize}" cy="${this.config.pointerSize}" r="${this.config.pointerSize - 2}"
                        fill="none" stroke="${this.config.pointerColor}" stroke-width="2"
                        stroke-dasharray="${2 * Math.PI * (this.config.pointerSize - 2)}"
                        stroke-dashoffset="${2 * Math.PI * (this.config.pointerSize - 2)}"
                        transform="rotate(-90 ${this.config.pointerSize} ${this.config.pointerSize})"
                        style="transition: stroke-dashoffset 0.1s linear;" />
                </svg>
            `;
            this.pointer.appendChild(this.dwellIndicator);

            // Gaze history canvas
            if (this.config.showGazeHistory) {
                this.gazeHistoryCanvas = document.createElement('canvas');
                this.gazeHistoryCanvas.id = 'gaze-history-canvas';
                this.gazeHistoryCanvas.style.cssText = `
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    pointer-events: none;
                    z-index: 999998;
                `;
                document.body.appendChild(this.gazeHistoryCanvas);
                this.gazeHistoryCanvas.width = window.innerWidth;
                this.gazeHistoryCanvas.height = window.innerHeight;
            }
        }

        async startXRSession() {
            try {
                // Request VR session
                this.xrSession = await navigator.xr.requestSession('immersive-vr', {
                    requiredFeatures: ['local-floor'],
                    optionalFeatures: ['eye-tracking'] // For Quest Pro
                });

                // Get reference space
                this.xrRefSpace = await this.xrSession.requestReferenceSpace('local-floor');

                // Start animation loop
                this.xrSession.requestAnimationFrame(this.onXRFrame.bind(this));

                // Handle session end
                this.xrSession.addEventListener('end', () => {
                    this.stopGazeTracking();
                });

                this.isActive = true;
                this.pointer.style.display = 'block';
                console.log('GazeTracker: XR session started');

            } catch (error) {
                console.error('GazeTracker: Failed to start XR session:', error);
                this.initMouseFallback();
            }
        }

        onXRFrame(time, frame) {
            if (!this.xrSession) return;

            // Get viewer pose (head position/orientation)
            const pose = frame.getViewerPose(this.xrRefSpace);
            if (pose) {
                // Get head orientation for gaze direction
                const view = pose.views[0]; // Use first view (monocular for gaze)
                const transform = view.transform;

                // Calculate gaze ray from head orientation
                // In VR, head direction typically represents gaze when no eye tracking
                const forward = [0, 0, -1]; // Forward vector in view space
                const matrix = transform.matrix;

                // Transform forward vector by view matrix to get world gaze direction
                const gazeDir = this.transformVector(forward, matrix);

                // Project gaze onto screen (simplified 2D projection)
                // This is a simplified approach - real implementation would raycast to DOM
                this.updateGazeFromDirection(gazeDir);
            }

            // Check for eye tracking data (Quest Pro)
            if (frame.session.enabledFeatures?.includes('eye-tracking')) {
                // Quest Pro eye tracking API (when available)
                // This is a placeholder for future WebXR eye tracking API
                // const eyePose = frame.getEyePose?.(this.xrRefSpace);
                // if (eyePose) {
                //     this.updateGazeFromEyePose(eyePose);
                // }
            }

            // Continue loop
            this.xrSession.requestAnimationFrame(this.onXRFrame.bind(this));
        }

        transformVector(vec, matrix) {
            // Simple matrix-vector multiplication for direction
            return [
                matrix[0] * vec[0] + matrix[4] * vec[1] + matrix[8] * vec[2],
                matrix[1] * vec[0] + matrix[5] * vec[1] + matrix[9] * vec[2],
                matrix[2] * vec[0] + matrix[6] * vec[1] + matrix[10] * vec[2]
            ];
        }

        updateGazeFromDirection(direction) {
            // Simplified: map 3D direction to 2D screen coordinates
            // In real scenario, would raycast against DOM elements
            const screenCenterX = window.innerWidth / 2;
            const screenCenterY = window.innerHeight / 2;

            // Map direction angles to screen offset
            const fov = 90; // degrees
            const offsetX = (direction[0] / Math.tan(fov * Math.PI / 360)) * screenCenterX;
            const offsetY = -(direction[1] / Math.tan(fov * Math.PI / 360)) * screenCenterY;

            this.gazeX = screenCenterX + offsetX;
            this.gazeY = screenCenterY + offsetY;

            this.updateGazePosition();
        }

        initMouseFallback() {
            // Use mouse as fallback for testing/development
            console.log('GazeTracker: Using mouse fallback mode');
            document.addEventListener('mousemove', (e) => {
                if (this.isActive) {
                    this.gazeX = e.clientX;
                    this.gazeY = e.clientY;
                    this.updateGazePosition();
                }
            });
            this.isActive = true;
            this.pointer.style.display = 'block';
        }

        updateGazePosition() {
            // Smooth gaze movement
            this.smoothedGazeX += (this.gazeX - this.smoothedGazeX) * this.config.smoothing;
            this.smoothedGazeY += (this.gazeY - this.smoothedGazeY) * this.config.smoothing;

            // Update pointer position
            this.pointer.style.left = `${this.smoothedGazeX - this.config.pointerSize / 2}px`;
            this.pointer.style.top = `${this.smoothedGazeY - this.config.pointerSize / 2}px`;

            // Get element at gaze position
            const element = document.elementFromPoint(this.smoothedGazeX, this.smoothedGazeY);

            // Handle element hover/dwell
            if (element !== this.currentElement) {
                this.onElementChange(element);
            }

            // Check for gaze scrolling
            this.handleGazeScroll();

            // Update gaze history
            this.updateGazeHistory();

            // Smart element prediction
            this.highlightNearbyElements();
        }

        onElementChange(element) {
            // Reset dwell timer
            this.dwellStartTime = null;
            this.updateDwellIndicator(0);

            // Remove highlight from previous element
            if (this.currentElement) {
                this.currentElement.style.outline = '';
            }

            this.currentElement = element;

            // Highlight new element if interactive
            if (element && this.isInteractiveElement(element)) {
                this.pointer.style.borderColor = '#ffff00'; // Yellow for interactive
                element.style.outline = '2px solid yellow';

                // Start dwell timer
                if (this.config.dwellClickEnabled) {
                    this.dwellStartTime = Date.now();
                    this.checkDwellClick();
                }

                // Smart zoom for small elements
                if (this.config.smartZoomEnabled) {
                    this.handleSmartZoom(element);
                }

                // Report to Python backend
                this.reportGazeElement(element);
            } else {
                this.pointer.style.borderColor = this.config.pointerColor;
            }
        }

        isInteractiveElement(element) {
            if (!element) return false;

            const tag = element.tagName.toLowerCase();
            const interactive = ['a', 'button', 'input', 'select', 'textarea', 'label'];

            return interactive.includes(tag) ||
                   element.onclick ||
                   element.role === 'button' ||
                   element.hasAttribute('data-index'); // browser-use indexed elements
        }

        checkDwellClick() {
            if (!this.dwellStartTime || !this.currentElement) return;

            const elapsed = Date.now() - this.dwellStartTime;
            const progress = Math.min(elapsed / this.config.dwellTime, 1);

            this.updateDwellIndicator(progress);

            if (progress >= 1) {
                // Dwell complete - trigger click
                this.gazeClick();
                this.dwellStartTime = null;
                this.updateDwellIndicator(0);
            } else {
                // Continue checking
                setTimeout(() => this.checkDwellClick(), 50);
            }
        }

        updateDwellIndicator(progress) {
            if (!this.dwellIndicator) return;

            const circle = this.dwellIndicator.querySelector('circle');
            if (circle) {
                const circumference = 2 * Math.PI * (this.config.pointerSize - 2);
                const offset = circumference * (1 - progress);
                circle.style.strokeDashoffset = offset;
            }
        }

        handleGazeScroll() {
            const scrollZone = this.config.gazeScrollZone;

            // Scroll down if looking at bottom
            if (this.smoothedGazeY > window.innerHeight - scrollZone) {
                window.scrollBy(0, this.config.gazeScrollSpeed);
            }
            // Scroll up if looking at top
            else if (this.smoothedGazeY < scrollZone) {
                window.scrollBy(0, -this.config.gazeScrollSpeed);
            }
        }

        handleSmartZoom(element) {
            const rect = element.getBoundingClientRect();
            const size = Math.min(rect.width, rect.height);

            if (size < this.config.smartZoomThreshold) {
                // Element is small - scale up pointer for better visibility
                this.pointer.style.transform = 'scale(1.5)';
            } else {
                this.pointer.style.transform = 'scale(1)';
            }
        }

        highlightNearbyElements() {
            // Find interactive elements near gaze position
            const radius = this.config.elementPredictionRadius;
            const elements = document.querySelectorAll('[data-index]'); // browser-use indexed elements

            elements.forEach(el => {
                const rect = el.getBoundingClientRect();
                const centerX = rect.left + rect.width / 2;
                const centerY = rect.top + rect.height / 2;

                const distance = Math.sqrt(
                    Math.pow(centerX - this.smoothedGazeX, 2) +
                    Math.pow(centerY - this.smoothedGazeY, 2)
                );

                if (distance < radius && el !== this.currentElement) {
                    // Highlight nearby element with faint outline
                    el.style.outline = '1px dashed rgba(0, 255, 0, 0.3)';
                } else if (el !== this.currentElement) {
                    el.style.outline = '';
                }
            });
        }

        updateGazeHistory() {
            if (!this.config.showGazeHistory || !this.gazeHistoryCanvas) return;

            const now = Date.now();
            this.gazeHistory.push({
                x: this.smoothedGazeX,
                y: this.smoothedGazeY,
                time: now
            });

            // Remove old history
            this.gazeHistory = this.gazeHistory.filter(
                point => now - point.time < this.config.historyDuration
            );

            // Draw history
            this.drawGazeHistory();
        }

        drawGazeHistory() {
            const canvas = this.gazeHistoryCanvas;
            const ctx = canvas.getContext('2d');

            ctx.clearRect(0, 0, canvas.width, canvas.height);

            if (this.gazeHistory.length < 2) return;

            ctx.strokeStyle = this.config.pointerColor;
            ctx.lineWidth = 2;
            ctx.globalAlpha = 0.3;

            ctx.beginPath();
            ctx.moveTo(this.gazeHistory[0].x, this.gazeHistory[0].y);

            for (let i = 1; i < this.gazeHistory.length; i++) {
                ctx.lineTo(this.gazeHistory[i].x, this.gazeHistory[i].y);
            }

            ctx.stroke();
            ctx.globalAlpha = 1.0;
        }

        handleKeyboard(event) {
            if (!this.isActive) return;

            switch(event.key) {
                case 'Enter':
                case ' ': // Space bar
                    event.preventDefault();
                    this.gazeClick();
                    break;
                case 'Escape':
                    this.stopGazeTracking();
                    break;
                case 'g': // Toggle gaze tracking
                    if (event.ctrlKey) {
                        event.preventDefault();
                        this.toggleGazeTracking();
                    }
                    break;
                case 'h': // Toggle gaze history
                    if (event.ctrlKey) {
                        event.preventDefault();
                        this.toggleGazeHistory();
                    }
                    break;
            }
        }

        gazeClick() {
            if (!this.currentElement) return;

            console.log('GazeTracker: Click at', this.smoothedGazeX, this.smoothedGazeY);

            // Visual feedback
            this.pointer.style.transform = 'scale(0.8)';
            setTimeout(() => {
                this.pointer.style.transform = 'scale(1)';
            }, 100);

            // Trigger click on element
            this.currentElement.click();

            // Report to Python backend
            this.reportGazeClick(this.currentElement);
        }

        reportGazeElement(element) {
            // Send gaze element data to Python backend
            const index = element.getAttribute('data-index');
            if (index !== null) {
                const event = new CustomEvent('gaze-element', {
                    detail: {
                        index: parseInt(index),
                        x: this.smoothedGazeX,
                        y: this.smoothedGazeY,
                        element: {
                            tag: element.tagName,
                            text: element.innerText?.substring(0, 100),
                            selector: this.getSelector(element)
                        }
                    }
                });
                document.dispatchEvent(event);
            }
        }

        reportGazeClick(element) {
            const index = element.getAttribute('data-index');
            const event = new CustomEvent('gaze-click', {
                detail: {
                    index: index ? parseInt(index) : null,
                    x: this.smoothedGazeX,
                    y: this.smoothedGazeY,
                    element: {
                        tag: element.tagName,
                        text: element.innerText?.substring(0, 100),
                        selector: this.getSelector(element)
                    }
                }
            });
            document.dispatchEvent(event);
        }

        getSelector(element) {
            if (element.id) return `#${element.id}`;
            if (element.className) return `${element.tagName}.${element.className.split(' ')[0]}`;
            return element.tagName;
        }

        async toggleGazeTracking() {
            if (this.isActive) {
                this.stopGazeTracking();
            } else {
                await this.startGazeTracking();
            }
        }

        async startGazeTracking() {
            if (this.isActive) return;

            if ('xr' in navigator && await navigator.xr.isSessionSupported('immersive-vr')) {
                await this.startXRSession();
            } else {
                this.initMouseFallback();
            }
        }

        stopGazeTracking() {
            this.isActive = false;
            this.pointer.style.display = 'none';

            if (this.xrSession) {
                this.xrSession.end();
                this.xrSession = null;
            }

            console.log('GazeTracker: Stopped');
        }

        toggleGazeHistory() {
            this.config.showGazeHistory = !this.config.showGazeHistory;

            if (this.config.showGazeHistory && !this.gazeHistoryCanvas) {
                this.createPointerUI();
            } else if (!this.config.showGazeHistory && this.gazeHistoryCanvas) {
                this.gazeHistoryCanvas.remove();
                this.gazeHistoryCanvas = null;
            }
        }

        updateConfig(newConfig) {
            this.config = { ...this.config, ...newConfig };

            // Update pointer appearance
            this.pointer.style.width = `${this.config.pointerSize}px`;
            this.pointer.style.height = `${this.config.pointerSize}px`;
            this.pointer.style.borderColor = this.config.pointerColor;
            this.pointer.style.opacity = this.config.pointerOpacity;
        }

        getState() {
            return {
                isActive: this.isActive,
                gazeX: this.smoothedGazeX,
                gazeY: this.smoothedGazeY,
                currentElement: this.currentElement ? {
                    tag: this.currentElement.tagName,
                    index: this.currentElement.getAttribute('data-index'),
                    text: this.currentElement.innerText?.substring(0, 100)
                } : null,
                config: this.config
            };
        }

        destroy() {
            this.stopGazeTracking();
            document.removeEventListener('keydown', this.keyboardHandler);
            this.pointer?.remove();
            this.gazeHistoryCanvas?.remove();
            delete window.gazeTracker;
        }
    }

    // Auto-initialize on load (but not auto-start)
    window.GazeTracker = GazeTracker;

    // Initialize with default config
    window.gazeTrackerInstance = new GazeTracker();

    console.log('GazeTracker: Loaded. Use Ctrl+G to toggle, or window.gazeTrackerInstance.startGazeTracking()');
})();
