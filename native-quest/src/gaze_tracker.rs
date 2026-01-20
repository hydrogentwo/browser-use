/**
 * Gaze Tracker
 *
 * Handles gaze tracking state, element detection, and interaction modes.
 */

use glam::Vec2;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::time::{Duration, Instant};

use crate::config::Config;
use crate::openxr_session::{GazeData, InputState};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Element {
    pub index: usize,
    pub x: f32,
    pub y: f32,
    pub width: f32,
    pub height: f32,
    pub tag: String,
    pub text: String,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Mode {
    Normal,
    LabelMode,
    VimiumMode,
}

pub struct GazeTracker {
    // Gaze state
    pub gaze_pos: Vec2,
    pub smoothed_gaze_pos: Vec2,
    smoothing_factor: f32,

    // Elements
    pub elements: Vec<Element>,
    pub current_element: Option<usize>,

    // Hunt-and-peck mode
    pub mode: Mode,
    pub labeled_elements: Vec<(String, Element)>,
    pub label_map: HashMap<String, usize>,

    // Selection box
    pub selection_box_active: bool,
    pub selection_box_pos: Vec2,
    selection_box_size: f32,

    // F key state
    f_key_down: bool,
    f_key_down_time: Option<Instant>,
    f_key_hold_threshold: Duration,

    // Dwell click
    dwell_start: Option<Instant>,
    dwell_duration: Duration,
    dwell_enabled: bool,

    // Config
    config: Config,
}

impl GazeTracker {
    pub fn new(config: &Config) -> Self {
        Self {
            gaze_pos: Vec2::ZERO,
            smoothed_gaze_pos: Vec2::ZERO,
            smoothing_factor: 0.3,
            elements: Vec::new(),
            current_element: None,
            mode: Mode::Normal,
            labeled_elements: Vec::new(),
            label_map: HashMap::new(),
            selection_box_active: false,
            selection_box_pos: Vec2::ZERO,
            selection_box_size: 200.0,
            f_key_down: false,
            f_key_down_time: None,
            f_key_hold_threshold: Duration::from_millis(100),
            dwell_start: None,
            dwell_duration: Duration::from_millis(1500),
            dwell_enabled: config.dwell_click_enabled,
            config: config.clone(),
        }
    }

    /// Update gaze tracking with new gaze data
    pub fn update(&mut self, gaze_data: GazeData) {
        // Update raw gaze position
        self.gaze_pos = gaze_data.screen_pos;

        // Apply smoothing
        self.smoothed_gaze_pos = self.smoothed_gaze_pos
            + (self.gaze_pos - self.smoothed_gaze_pos) * self.smoothing_factor;

        // Update selection box position if active
        if self.selection_box_active {
            self.selection_box_pos = self.smoothed_gaze_pos;
        }

        // Find element under gaze
        let prev_element = self.current_element;
        self.current_element = self.find_element_at(self.smoothed_gaze_pos);

        // Handle dwell click
        if self.dwell_enabled && self.current_element.is_some() {
            if self.current_element == prev_element {
                // Still on same element
                if self.dwell_start.is_none() {
                    self.dwell_start = Some(Instant::now());
                } else if self.dwell_start.unwrap().elapsed() >= self.dwell_duration {
                    // Dwell complete - click
                    self.click_current_element();
                    self.dwell_start = None;
                }
            } else {
                // Changed element - reset dwell
                self.dwell_start = None;
            }
        } else {
            self.dwell_start = None;
        }
    }

    /// Update elements from backend
    pub fn update_elements(&mut self, elements: Vec<Element>) {
        self.elements = elements;

        // Clear labels if elements changed
        if self.mode == Mode::LabelMode {
            self.hide_labels();
        }
    }

    /// Handle input from controllers or keyboard
    pub fn handle_input(&mut self, input: InputState) {
        // Handle F key (trigger)
        if input.f_key_pressed && !self.f_key_down {
            // F key pressed
            self.f_key_down = true;
            self.f_key_down_time = Some(Instant::now());

            // Check for hold after threshold
            // (Will be handled in next frame if still pressed)
        } else if !input.f_key_pressed && self.f_key_down {
            // F key released
            let press_duration = self.f_key_down_time.unwrap().elapsed();

            if press_duration < self.f_key_hold_threshold {
                // Quick press - label all elements
                self.label_all_elements();
            } else {
                // Was a hold - hide selection box and label elements inside
                self.hide_selection_box();
                self.label_elements_in_box();
            }

            self.f_key_down = false;
            self.f_key_down_time = None;
        }

        // Check if F key held long enough for selection box
        if self.f_key_down {
            if let Some(down_time) = self.f_key_down_time {
                if down_time.elapsed() >= self.f_key_hold_threshold && !self.selection_box_active {
                    self.show_selection_box();
                }
            }
        }

        // Handle Space key (high trigger value)
        if input.space_pressed {
            self.toggle_vimium_mode();
        }
    }

    /// Find element at given screen position
    fn find_element_at(&self, pos: Vec2) -> Option<usize> {
        for (i, elem) in self.elements.iter().enumerate() {
            if pos.x >= elem.x
                && pos.x <= elem.x + elem.width
                && pos.y >= elem.y
                && pos.y <= elem.y + elem.height
            {
                return Some(i);
            }
        }
        None
    }

    /// Label all visible elements
    pub fn label_all_elements(&mut self) {
        self.mode = Mode::LabelMode;
        self.labeled_elements.clear();
        self.label_map.clear();

        let labels = self.generate_labels(self.elements.len());

        for (i, elem) in self.elements.iter().enumerate() {
            let label = labels[i].clone();
            self.labeled_elements.push((label.clone(), elem.clone()));
            self.label_map.insert(label, i);
        }
    }

    /// Show selection box following gaze
    fn show_selection_box(&mut self) {
        self.selection_box_active = true;
        self.selection_box_pos = self.smoothed_gaze_pos;
    }

    /// Hide selection box
    fn hide_selection_box(&mut self) {
        self.selection_box_active = false;
    }

    /// Label only elements inside selection box
    pub fn label_elements_in_box(&mut self) {
        self.mode = Mode::LabelMode;
        self.labeled_elements.clear();
        self.label_map.clear();

        // Find elements in box
        let box_left = self.selection_box_pos.x - self.selection_box_size / 2.0;
        let box_top = self.selection_box_pos.y - self.selection_box_size / 2.0;
        let box_right = box_left + self.selection_box_size;
        let box_bottom = box_top + self.selection_box_size;

        let elements_in_box: Vec<&Element> = self
            .elements
            .iter()
            .filter(|elem| {
                let center_x = elem.x + elem.width / 2.0;
                let center_y = elem.y + elem.height / 2.0;

                center_x >= box_left
                    && center_x <= box_right
                    && center_y >= box_top
                    && center_y <= box_bottom
            })
            .collect();

        let labels = self.generate_labels(elements_in_box.len());

        for (i, elem) in elements_in_box.iter().enumerate() {
            let label = labels[i].clone();
            self.labeled_elements.push((label.clone(), (*elem).clone()));
            self.label_map.insert(label, elem.index);
        }
    }

    /// Hide labels
    pub fn hide_labels(&mut self) {
        self.mode = Mode::Normal;
        self.labeled_elements.clear();
        self.label_map.clear();
    }

    /// Toggle vimium mode
    fn toggle_vimium_mode(&mut self) {
        match self.mode {
            Mode::LabelMode => {
                self.hide_labels();
                self.mode = Mode::VimiumMode;
            }
            Mode::VimiumMode => {
                self.mode = Mode::Normal;
            }
            Mode::Normal => {}
        }
    }

    /// Click element by label
    pub fn click_label(&mut self, label: &str) -> Option<usize> {
        self.label_map.get(label).copied()
    }

    /// Click current element under gaze
    pub fn click_current_element(&mut self) -> Option<usize> {
        self.current_element
    }

    /// Generate alphabetical labels (a-z, aa-az, etc.)
    fn generate_labels(&self, count: usize) -> Vec<String> {
        let mut labels = Vec::new();
        let chars = "abcdefghijklmnopqrstuvwxyz";

        for i in 0..count {
            if i < 26 {
                labels.push(chars.chars().nth(i).unwrap().to_string());
            } else {
                let first = i / 26 - 1;
                let second = i % 26;
                labels.push(format!(
                    "{}{}",
                    chars.chars().nth(first).unwrap(),
                    chars.chars().nth(second).unwrap()
                ));
            }
        }

        labels
    }

    /// Get dwell progress (0.0 - 1.0)
    pub fn get_dwell_progress(&self) -> f32 {
        if let Some(start) = self.dwell_start {
            (start.elapsed().as_secs_f32() / self.dwell_duration.as_secs_f32()).min(1.0)
        } else {
            0.0
        }
    }
}
