/**
 * Renderer with GUI
 *
 * Handles wgpu rendering and egui GUI for pointer, labels, and selection box.
 */

use anyhow::Result;
use egui::{Context, FontDefinitions, FontFamily, Style};
use glam::Vec2;
use wgpu;

use crate::config::Config;
use crate::gaze_tracker::{GazeTracker, Mode};
use crate::openxr_session::{FrameState, OpenXRSession};

pub struct Renderer {
    // wgpu
    device: wgpu::Device,
    queue: wgpu::Queue,

    // egui
    egui_ctx: Context,
    egui_renderer: egui_wgpu::Renderer,

    // Config
    config: Config,
}

impl Renderer {
    pub fn new(_xr_session: &OpenXRSession, config: &Config) -> Result<Self> {
        // Initialize wgpu
        let instance = wgpu::Instance::new(wgpu::InstanceDescriptor {
            backends: wgpu::Backends::all(),
            ..Default::default()
        });

        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            ..Default::default()
        }))
        .ok_or_else(|| anyhow::anyhow!("Failed to find adapter"))?;

        let (device, queue) = pollster::block_on(adapter.request_device(
            &wgpu::DeviceDescriptor {
                label: Some("Browser-Use Quest Device"),
                required_features: wgpu::Features::empty(),
                required_limits: wgpu::Limits::default(),
            },
            None,
        ))?;

        // Initialize egui
        let egui_ctx = Context::default();

        // Customize fonts for VR
        let mut fonts = FontDefinitions::default();
        fonts
            .families
            .get_mut(&FontFamily::Proportional)
            .unwrap()
            .insert(0, "NotoSans-Regular".to_owned());

        egui_ctx.set_fonts(fonts);

        // Customize style for VR
        let mut style = Style::default();
        style.spacing.item_spacing = egui::vec2(8.0, 8.0);
        style.spacing.button_padding = egui::vec2(6.0, 4.0);
        egui_ctx.set_style(style);

        // Create egui renderer
        let egui_renderer = egui_wgpu::Renderer::new(
            &device,
            wgpu::TextureFormat::Rgba8UnormSrgb,
            None,
            1,
        );

        Ok(Self {
            device,
            queue,
            egui_ctx,
            egui_renderer,
            config: config.clone(),
        })
    }

    pub fn render(
        &mut self,
        _xr_session: &OpenXRSession,
        _frame_state: &FrameState,
        gaze_tracker: &GazeTracker,
    ) -> Result<()> {
        // Begin egui frame
        let raw_input = egui::RawInput {
            screen_rect: Some(egui::Rect::from_min_size(
                egui::Pos2::ZERO,
                egui::vec2(1920.0, 1080.0), // Quest 3 resolution per eye
            )),
            ..Default::default()
        };

        self.egui_ctx.begin_frame(raw_input);

        // Render UI
        self.render_ui(gaze_tracker)?;

        // End egui frame
        let full_output = self.egui_ctx.end_frame();

        // Process egui output
        // In full implementation, would render primitives to OpenXR swapchain

        Ok(())
    }

    fn render_ui(&self, gaze_tracker: &GazeTracker) -> Result<()> {
        // Render gaze pointer
        self.render_pointer(gaze_tracker);

        // Render selection box if active
        if gaze_tracker.selection_box_active {
            self.render_selection_box(gaze_tracker);
        }

        // Render labels if in label mode
        if gaze_tracker.mode == Mode::LabelMode {
            self.render_labels(gaze_tracker);
        }

        // Render HUD
        self.render_hud(gaze_tracker);

        Ok(())
    }

    fn render_pointer(&self, gaze_tracker: &GazeTracker) {
        let pos = gaze_tracker.smoothed_gaze_pos;
        let size = self.config.pointer_size as f32;

        // Draw pointer circle
        egui::Window::new("pointer")
            .title_bar(false)
            .resizable(false)
            .fixed_pos(egui::pos2(pos.x - size / 2.0, pos.y - size / 2.0))
            .fixed_size(egui::vec2(size, size))
            .frame(egui::Frame::none())
            .show(&self.egui_ctx, |ui| {
                let painter = ui.painter();

                // Draw circle
                painter.circle_stroke(
                    egui::pos2(size / 2.0, size / 2.0),
                    size / 2.0,
                    egui::Stroke::new(3.0, egui::Color32::from_rgb(0, 255, 0)),
                );

                // Draw dwell indicator
                if self.config.dwell_click_enabled {
                    let progress = gaze_tracker.get_dwell_progress();
                    if progress > 0.0 {
                        painter.circle_filled(
                            egui::pos2(size / 2.0, size / 2.0),
                            size / 2.0 * progress,
                            egui::Color32::from_rgba_unmultiplied(0, 255, 0, 100),
                        );
                    }
                }
            });
    }

    fn render_selection_box(&self, gaze_tracker: &GazeTracker) {
        let pos = gaze_tracker.selection_box_pos;
        let box_size = 200.0;

        egui::Window::new("selection_box")
            .title_bar(false)
            .resizable(false)
            .fixed_pos(egui::pos2(pos.x - box_size / 2.0, pos.y - box_size / 2.0))
            .fixed_size(egui::vec2(box_size, box_size))
            .frame(egui::Frame::none())
            .show(&self.egui_ctx, |ui| {
                let painter = ui.painter();

                // Draw selection box
                painter.rect_stroke(
                    egui::Rect::from_min_size(
                        egui::pos2(0.0, 0.0),
                        egui::vec2(box_size, box_size),
                    ),
                    8.0,
                    egui::Stroke::new(3.0, egui::Color32::from_rgb(255, 102, 0)),
                );

                // Add glow effect
                painter.rect_stroke(
                    egui::Rect::from_min_size(
                        egui::pos2(-2.0, -2.0),
                        egui::vec2(box_size + 4.0, box_size + 4.0),
                    ),
                    8.0,
                    egui::Stroke::new(1.0, egui::Color32::from_rgba_unmultiplied(255, 102, 0, 50)),
                );
            });
    }

    fn render_labels(&self, gaze_tracker: &GazeTracker) {
        for (label, element) in &gaze_tracker.labeled_elements {
            egui::Window::new(format!("label_{}", label))
                .title_bar(false)
                .resizable(false)
                .fixed_pos(egui::pos2(element.x, element.y))
                .frame(egui::Frame {
                    fill: egui::Color32::from_rgb(255, 102, 0),
                    stroke: egui::Stroke::NONE,
                    rounding: egui::Rounding::same(3.0),
                    inner_margin: egui::Margin::same(4.0),
                    ..Default::default()
                })
                .show(&self.egui_ctx, |ui| {
                    ui.label(
                        egui::RichText::new(label.to_uppercase())
                            .color(egui::Color32::WHITE)
                            .monospace()
                            .size(16.0)
                            .strong(),
                    );
                });
        }
    }

    fn render_hud(&self, gaze_tracker: &GazeTracker) {
        // Top-right HUD with mode and instructions
        egui::Window::new("hud")
            .title_bar(false)
            .resizable(false)
            .fixed_pos(egui::pos2(1600.0, 20.0))
            .fixed_size(egui::vec2(300.0, 200.0))
            .frame(egui::Frame {
                fill: egui::Color32::from_rgba_unmultiplied(0, 0, 0, 180),
                stroke: egui::Stroke::new(1.0, egui::Color32::from_rgb(0, 255, 0)),
                rounding: egui::Rounding::same(8.0),
                inner_margin: egui::Margin::same(10.0),
                ..Default::default()
            })
            .show(&self.egui_ctx, |ui| {
                ui.heading("Browser-Use Quest");

                ui.separator();

                // Show current mode
                let mode_text = match gaze_tracker.mode {
                    Mode::Normal => "Normal Mode",
                    Mode::LabelMode => "Label Mode",
                    Mode::VimiumMode => "Vimium Mode",
                };
                ui.label(format!("Mode: {}", mode_text));

                ui.separator();

                // Show instructions
                ui.label("Controls:");
                ui.label("• Trigger: F key (tap/hold)");
                ui.label("• Squeeze: Space key");
                ui.label("• Gaze: Move pointer");

                ui.separator();

                ui.label(format!("Elements: {}", gaze_tracker.elements.len()));
                if gaze_tracker.mode == Mode::LabelMode {
                    ui.label(format!("Labeled: {}", gaze_tracker.labeled_elements.len()));
                }
            });
    }
}
