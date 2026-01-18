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
                // Hunt and peck mode
                selectionBoxSize: config.selectionBoxSize || 200, // size of selection box
                selectionBoxColor: config.selectionBoxColor || '#ff6600',
                labelStyle: config.labelStyle || 'letters', // 'letters' or 'numbers'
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

            // Hunt and peck mode state
            this.fKeyPressed = false;
            this.fKeyPressTime = null;
            this.fKeyHoldThreshold = 100; // ms to distinguish press vs hold
            this.selectionBoxActive = false;
            this.labeledElements = [];
            this.labeledElementsMap = {};
            this.labelsVisible = false;
            this.vimiumMode = false;

            // UI Elements
            this.pointer = null;
            this.dwellIndicator = null;
            this.gazeHistoryCanvas = null;
            this.selectionBox = null;
            this.labelContainer = null;

            // Event listeners
            this.keyboardHandler = this.handleKeyboard.bind(this);
            this.keyUpHandler = this.handleKeyUp.bind(this);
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
            document.addEventListener('keyup', this.keyUpHandler);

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

            // Selection box UI
            this.createSelectionBox();

            // Label container UI
            this.createLabelContainer();
        }

        createSelectionBox() {
            this.selectionBox = document.createElement('div');
            this.selectionBox.id = 'gaze-selection-box';
            this.selectionBox.style.cssText = `
                position: fixed;
                width: ${this.config.selectionBoxSize}px;
                height: ${this.config.selectionBoxSize}px;
                border: 3px solid ${this.config.selectionBoxColor};
                border-radius: 8px;
                pointer-events: none;
                z-index: 999997;
                display: none;
                opacity: 0.8;
                box-shadow: 0 0 20px ${this.config.selectionBoxColor};
                transition: transform 0.05s ease-out;
            `;
            document.body.appendChild(this.selectionBox);
        }

        createLabelContainer() {
            this.labelContainer = document.createElement('div');
            this.labelContainer.id = 'gaze-label-container';
            this.labelContainer.style.cssText = `
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                pointer-events: none;
                z-index: 999996;
                display: none;
            `;
            document.body.appendChild(this.labelContainer);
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

            // Update selection box position if active
            if (this.selectionBoxActive) {
                this.updateSelectionBoxPosition();
            }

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

            // Handle labeled element selection (when labels are visible)
            if (this.labelsVisible && !event.ctrlKey) {
                const key = event.key.toLowerCase();
                if (this.labeledElementsMap[key]) {
                    event.preventDefault();
                    this.clickLabeledElement(key);
                    return;
                }
            }

            // Handle vimium-style navigation (when in vimium mode)
            if (this.vimiumMode && !event.ctrlKey) {
                switch(event.key.toLowerCase()) {
                    case 'j':
                        event.preventDefault();
                        window.scrollBy(0, 60);
                        return;
                    case 'k':
                        event.preventDefault();
                        window.scrollBy(0, -60);
                        return;
                    case 'd':
                        event.preventDefault();
                        window.scrollBy(0, window.innerHeight / 2);
                        return;
                    case 'u':
                        event.preventDefault();
                        window.scrollBy(0, -window.innerHeight / 2);
                        return;
                    case 'g':
                        if (this.lastKeyWasG) {
                            event.preventDefault();
                            window.scrollTo(0, 0);
                            this.lastKeyWasG = false;
                            return;
                        }
                        this.lastKeyWasG = true;
                        setTimeout(() => { this.lastKeyWasG = false; }, 500);
                        return;
                    case 'G':
                        event.preventDefault();
                        window.scrollTo(0, document.body.scrollHeight);
                        return;
                }
            }

            // Standard keyboard shortcuts
            switch(event.key) {
                case 'f':
                case 'F':
                    if (!this.fKeyPressed) {
                        event.preventDefault();
                        this.fKeyPressed = true;
                        this.fKeyPressTime = Date.now();

                        // Check if it's a quick press or hold
                        setTimeout(() => {
                            if (this.fKeyPressed && Date.now() - this.fKeyPressTime >= this.fKeyHoldThreshold) {
                                // Hold detected - show selection box
                                this.showSelectionBox();
                            }
                        }, this.fKeyHoldThreshold);
                    }
                    break;

                case 'Enter':
                    if (!this.labelsVisible) {
                        event.preventDefault();
                        this.gazeClick();
                    }
                    break;

                case ' ': // Space bar
                    event.preventDefault();
                    if (this.labelsVisible) {
                        // Toggle to vimium mode
                        this.hideLabels();
                        this.vimiumMode = true;
                        console.log('GazeTracker: Vimium mode enabled (j/k/d/u/gg/G)');
                    } else if (this.vimiumMode) {
                        // Toggle back to normal mode
                        this.vimiumMode = false;
                        console.log('GazeTracker: Normal mode enabled');
                    } else {
                        // Normal click
                        this.gazeClick();
                    }
                    break;

                case 'Escape':
                    if (this.labelsVisible) {
                        this.hideLabels();
                    } else if (this.vimiumMode) {
                        this.vimiumMode = false;
                        console.log('GazeTracker: Normal mode enabled');
                    } else {
                        this.stopGazeTracking();
                    }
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

        handleKeyUp(event) {
            if (!this.isActive) return;

            if (event.key === 'f' || event.key === 'F') {
                event.preventDefault();
                const pressDuration = Date.now() - this.fKeyPressTime;

                if (pressDuration < this.fKeyHoldThreshold) {
                    // Quick press - label clickable elements at current gaze
                    this.labelClickableElements();
                } else {
                    // Was a hold - hide selection box and label elements inside it
                    this.hideSelectionBox();
                    this.labelElementsInBox();
                }

                this.fKeyPressed = false;
                this.fKeyPressTime = null;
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

        // Selection Box Methods
        showSelectionBox() {
            this.selectionBoxActive = true;
            this.selectionBox.style.display = 'block';
            this.updateSelectionBoxPosition();
            console.log('GazeTracker: Selection box active (move gaze to select area)');
        }

        hideSelectionBox() {
            this.selectionBoxActive = false;
            this.selectionBox.style.display = 'none';
        }

        updateSelectionBoxPosition() {
            if (!this.selectionBoxActive) return;

            const boxSize = this.config.selectionBoxSize;
            const left = this.smoothedGazeX - boxSize / 2;
            const top = this.smoothedGazeY - boxSize / 2;

            this.selectionBox.style.left = `${left}px`;
            this.selectionBox.style.top = `${top}px`;
        }

        // Labeling Methods
        labelClickableElements() {
            // Label all clickable elements visible on screen (using browser-use indexed elements)
            const elements = document.querySelectorAll('[data-index]');
            this.labelElements(Array.from(elements));
            console.log(`GazeTracker: Labeled ${this.labeledElements.length} clickable elements`);
        }

        labelElementsInBox() {
            if (!this.selectionBox) return;

            const boxRect = {
                left: parseFloat(this.selectionBox.style.left),
                top: parseFloat(this.selectionBox.style.top),
                width: this.config.selectionBoxSize,
                height: this.config.selectionBoxSize
            };

            // Find all clickable elements (using browser-use indexed elements)
            const allElements = document.querySelectorAll('[data-index]');
            const elementsInBox = Array.from(allElements).filter(el => {
                const rect = el.getBoundingClientRect();
                const centerX = rect.left + rect.width / 2;
                const centerY = rect.top + rect.height / 2;

                return centerX >= boxRect.left &&
                       centerX <= boxRect.left + boxRect.width &&
                       centerY >= boxRect.top &&
                       centerY <= boxRect.top + boxRect.height;
            });

            this.labelElements(elementsInBox);
            console.log(`GazeTracker: Labeled ${this.labeledElements.length} elements in selection box`);
        }

        labelElements(elements) {
            // Clear existing labels
            this.hideLabels();

            // Generate labels (a-z, then aa-az, ba-bz, etc.)
            const labels = this.generateLabels(elements.length);

            this.labeledElements = [];
            this.labeledElementsMap = {};

            elements.forEach((element, index) => {
                const label = labels[index];
                if (!label) return;

                const rect = element.getBoundingClientRect();

                // Create label element
                const labelEl = document.createElement('div');
                labelEl.className = 'gaze-label';
                labelEl.textContent = label.toUpperCase();
                labelEl.style.cssText = `
                    position: fixed;
                    left: ${rect.left}px;
                    top: ${rect.top}px;
                    background: ${this.config.selectionBoxColor};
                    color: white;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-family: monospace;
                    font-size: 14px;
                    font-weight: bold;
                    z-index: 999999;
                    pointer-events: none;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.3);
                `;

                this.labelContainer.appendChild(labelEl);

                // Store mapping
                this.labeledElements.push({
                    label: label,
                    element: element,
                    labelElement: labelEl
                });
                this.labeledElementsMap[label] = element;
            });

            this.labelContainer.style.display = 'block';
            this.labelsVisible = true;
        }

        generateLabels(count) {
            // Generate label sequence: a-z, aa-az, ba-bz, etc.
            const labels = [];
            const chars = 'abcdefghijklmnopqrstuvwxyz';

            for (let i = 0; i < count; i++) {
                if (i < 26) {
                    labels.push(chars[i]);
                } else {
                    const first = Math.floor(i / 26) - 1;
                    const second = i % 26;
                    labels.push(chars[first] + chars[second]);
                }
            }

            return labels;
        }

        hideLabels() {
            this.labelContainer.innerHTML = '';
            this.labelContainer.style.display = 'none';
            this.labeledElements = [];
            this.labeledElementsMap = {};
            this.labelsVisible = false;
        }

        clickLabeledElement(label) {
            const element = this.labeledElementsMap[label];
            if (!element) return;

            console.log(`GazeTracker: Clicking labeled element "${label}"`);

            // Visual feedback
            this.pointer.style.transform = 'scale(0.8)';
            setTimeout(() => {
                this.pointer.style.transform = 'scale(1)';
            }, 100);

            // Click the element
            element.click();

            // Hide labels after clicking
            this.hideLabels();

            // Report click
            this.reportGazeClick(element);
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
            document.removeEventListener('keyup', this.keyUpHandler);
            this.pointer?.remove();
            this.gazeHistoryCanvas?.remove();
            this.selectionBox?.remove();
            this.labelContainer?.remove();
            delete window.gazeTracker;
        }
    }

    // Auto-initialize on load (but not auto-start)
    window.GazeTracker = GazeTracker;

    // Initialize with default config
    window.gazeTrackerInstance = new GazeTracker();

    console.log('GazeTracker: Loaded. Use Ctrl+G to toggle, or window.gazeTrackerInstance.startGazeTracking()');
})();
