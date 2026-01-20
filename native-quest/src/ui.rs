/**
 * UI Module
 *
 * Additional UI utilities and components.
 */

// Placeholder for additional UI components
// Most UI is handled in renderer.rs with egui

pub mod components {
    use egui::Color32;

    /// Parse hex color to Color32
    pub fn hex_to_color32(hex: &str) -> Color32 {
        let hex = hex.trim_start_matches('#');

        if hex.len() == 6 {
            let r = u8::from_str_radix(&hex[0..2], 16).unwrap_or(0);
            let g = u8::from_str_radix(&hex[2..4], 16).unwrap_or(0);
            let b = u8::from_str_radix(&hex[4..6], 16).unwrap_or(0);
            Color32::from_rgb(r, g, b)
        } else {
            Color32::WHITE
        }
    }

    /// Draw keyboard hint
    pub fn keyboard_hint(ui: &mut egui::Ui, key: &str, description: &str) {
        ui.horizontal(|ui| {
            ui.label(
                egui::RichText::new(key)
                    .monospace()
                    .color(Color32::from_rgb(0, 255, 0)),
            );
            ui.label(":");
            ui.label(description);
        });
    }
}
