/**
 * OpenXR Session Management
 *
 * Handles OpenXR initialization, session lifecycle, and gaze data retrieval.
 */

use anyhow::{Context, Result};
use glam::{Vec2, Vec3, Quat};
use log::{info, warn};
use openxr as xr;

use crate::config::Config;

pub struct OpenXRSession {
    instance: xr::Instance,
    system: xr::SystemId,
    session: xr::Session<xr::AnyGraphics>,
    space: xr::Space,
    frame_wait: xr::FrameWaiter,
    frame_stream: xr::FrameStream<xr::AnyGraphics>,

    // Eye tracking extension (Quest Pro)
    eye_gaze_action: Option<xr::Action<xr::Posef>>,

    // Controller actions
    action_set: xr::ActionSet,
    grip_pose: xr::Action<xr::Posef>,
    trigger: xr::Action<f32>,

    // State
    session_running: bool,
}

#[derive(Debug, Clone)]
pub struct GazeData {
    pub origin: Vec3,
    pub direction: Vec3,
    pub screen_pos: Vec2,
    pub is_eye_tracking: bool, // true if from eye tracker, false if from head pose
    pub confidence: f32,
}

#[derive(Debug)]
pub enum XREvent {
    SessionStateChanged(xr::SessionState),
    InstanceLossPending,
}

pub struct FrameState {
    pub predicted_display_time: xr::Time,
}

pub struct InputState {
    pub f_key_pressed: bool,
    pub space_pressed: bool,
    pub trigger_value: f32,
    pub controller_pose: Option<(Vec3, Quat)>,
}

impl OpenXRSession {
    pub fn new(config: &Config) -> Result<Self> {
        info!("Initializing OpenXR session");

        // Create OpenXR instance
        let entry = xr::Entry::linked();
        let extensions = entry.enumerate_extensions()?;

        info!("Available OpenXR extensions:");
        for ext in &extensions {
            info!("  - {}", ext);
        }

        // Check for eye tracking support (Quest Pro)
        let has_eye_tracking = extensions.contains(&xr::ExtensionSet::FB_eye_tracking_social);

        let mut enabled_extensions = xr::ExtensionSet::default();
        if has_eye_tracking {
            info!("Eye tracking extension available!");
            enabled_extensions |= xr::ExtensionSet::FB_eye_tracking_social;
        }

        let instance = entry.create_instance(
            &xr::ApplicationInfo {
                application_name: "Browser-Use Quest",
                application_version: 1,
                engine_name: "Browser-Use",
                engine_version: 1,
            },
            &enabled_extensions,
            &[],
        )?;

        let instance_props = instance.properties()?;
        info!(
            "Loaded OpenXR runtime: {} {}",
            instance_props.runtime_name, instance_props.runtime_version
        );

        // Get system
        let system = instance.system(xr::FormFactor::HEAD_MOUNTED_DISPLAY)?;

        // Get system properties
        let system_props = instance.system_properties(system)?;
        info!(
            "Using system: {}",
            if let Some(name) = system_props.system_name.to_str() {
                name
            } else {
                "Unknown"
            }
        );

        info!("Eye tracking support: {}", has_eye_tracking);

        // Create session
        // Note: Graphics binding would be initialized here for full implementation
        // For now, using AnyGraphics placeholder
        let (session, frame_wait, frame_stream) = unsafe {
            instance.create_session::<xr::AnyGraphics>(
                system,
                &xr::SessionCreateInfo::default(),
            )?
        };

        info!("Session created");

        // Create reference space
        let space = session.create_reference_space(
            xr::ReferenceSpaceType::STAGE,
            xr::Posef::IDENTITY,
        )?;

        // Create action set
        let action_set = instance.create_action_set("browser_use", "Browser-Use Actions", 0)?;

        // Create actions
        let grip_pose = action_set.create_action::<xr::Posef>(
            "grip_pose",
            "Grip Pose",
            &[],
        )?;

        let trigger = action_set.create_action::<f32>(
            "trigger",
            "Trigger",
            &[],
        )?;

        // Attach action set
        session.attach_action_sets(&[&action_set])?;

        // Eye tracking action (if available)
        let eye_gaze_action = if has_eye_tracking {
            Some(action_set.create_action::<xr::Posef>(
                "eye_gaze",
                "Eye Gaze",
                &[],
            )?)
        } else {
            None
        };

        info!("Actions created");

        Ok(Self {
            instance,
            system,
            session,
            space,
            frame_wait,
            frame_stream,
            eye_gaze_action,
            action_set,
            grip_pose,
            trigger,
            session_running: false,
        })
    }

    pub fn poll_event(&mut self) -> Result<Option<XREvent>> {
        let mut buffer = xr::EventDataBuffer::new();

        match self.instance.poll_event(&mut buffer)? {
            Some(xr::Event::SessionStateChanged(e)) => {
                info!("Session state changed to {:?}", e.state());

                match e.state() {
                    xr::SessionState::READY => {
                        self.session.begin(xr::ViewConfigurationType::PRIMARY_STEREO)?;
                        self.session_running = true;
                    }
                    xr::SessionState::STOPPING => {
                        self.session.end()?;
                        self.session_running = false;
                    }
                    xr::SessionState::EXITING | xr::SessionState::LOSS_PENDING => {
                        return Ok(Some(XREvent::InstanceLossPending));
                    }
                    _ => {}
                }

                Ok(Some(XREvent::SessionStateChanged(e.state())))
            }
            Some(xr::Event::InstanceLossPending(_)) => {
                Ok(Some(XREvent::InstanceLossPending))
            }
            _ => Ok(None),
        }
    }

    pub fn wait_frame(&mut self) -> Result<FrameState> {
        let frame_state = self.frame_wait.wait()?;

        Ok(FrameState {
            predicted_display_time: frame_state.predicted_display_time,
        })
    }

    pub fn begin_frame(&mut self) -> Result<()> {
        self.frame_stream.begin()?;
        Ok(())
    }

    pub fn end_frame(&mut self, _frame_state: &FrameState) -> Result<()> {
        // In full implementation, would submit rendered layers here
        self.frame_stream.end(
            _frame_state.predicted_display_time,
            xr::EnvironmentBlendMode::OPAQUE,
            &[],
        )?;
        Ok(())
    }

    pub fn get_gaze_data(&self, frame_state: &FrameState) -> Result<Option<GazeData>> {
        if !self.session_running {
            return Ok(None);
        }

        // Try eye tracking first (Quest Pro)
        if let Some(eye_gaze) = &self.eye_gaze_action {
            if let Ok((location, _)) = eye_gaze.state(&self.session, xr::Path::NULL) {
                if location.location_flags.contains(xr::SpaceLocationFlags::ORIENTATION_VALID) {
                    let pose = location.pose;
                    let origin = Vec3::new(
                        pose.position.x,
                        pose.position.y,
                        pose.position.z,
                    );

                    // Get forward direction from orientation
                    let orientation = Quat::from_xyzw(
                        pose.orientation.x,
                        pose.orientation.y,
                        pose.orientation.z,
                        pose.orientation.w,
                    );
                    let direction = orientation * Vec3::NEG_Z; // Forward is -Z in OpenXR

                    // Project to screen coordinates (simplified)
                    let screen_pos = self.project_to_screen(origin, direction);

                    return Ok(Some(GazeData {
                        origin,
                        direction,
                        screen_pos,
                        is_eye_tracking: true,
                        confidence: 1.0,
                    }));
                }
            }
        }

        // Fallback to head tracking (Quest 3)
        let (view_flags, views) = self.session.locate_views(
            xr::ViewConfigurationType::PRIMARY_STEREO,
            frame_state.predicted_display_time,
            &self.space,
        )?;

        if view_flags.contains(xr::ViewStateFlags::ORIENTATION_VALID) && !views.is_empty() {
            let view = &views[0]; // Use first view (left eye)
            let pose = view.pose;

            let origin = Vec3::new(
                pose.position.x,
                pose.position.y,
                pose.position.z,
            );

            let orientation = Quat::from_xyzw(
                pose.orientation.x,
                pose.orientation.y,
                pose.orientation.z,
                pose.orientation.w,
            );
            let direction = orientation * Vec3::NEG_Z;

            let screen_pos = self.project_to_screen(origin, direction);

            return Ok(Some(GazeData {
                origin,
                direction,
                screen_pos,
                is_eye_tracking: false,
                confidence: 0.8,
            }));
        }

        Ok(None)
    }

    pub fn get_input(&self) -> Result<Option<InputState>> {
        if !self.session_running {
            return Ok(None);
        }

        // Sync actions
        self.session.sync_actions(&[xr::ActiveActionSet::new(&self.action_set)])?;

        // Get trigger value
        let trigger_state = self.trigger.state(&self.session, xr::Path::NULL)?;
        let trigger_value = if trigger_state.is_active {
            trigger_state.current_state
        } else {
            0.0
        };

        // Get controller pose
        let controller_pose = if let Ok((location, _)) = self.grip_pose.state(&self.session, xr::Path::NULL) {
            if location.location_flags.contains(xr::SpaceLocationFlags::POSITION_VALID | xr::SpaceLocationFlags::ORIENTATION_VALID) {
                let pose = location.pose;
                Some((
                    Vec3::new(pose.position.x, pose.position.y, pose.position.z),
                    Quat::from_xyzw(pose.orientation.x, pose.orientation.y, pose.orientation.z, pose.orientation.w),
                ))
            } else {
                None
            }
        } else {
            None
        };

        // Map trigger to F key (trigger click) and space (trigger hold)
        let f_key_pressed = trigger_value > 0.2 && trigger_value < 0.8;
        let space_pressed = trigger_value >= 0.8;

        Ok(Some(InputState {
            f_key_pressed,
            space_pressed,
            trigger_value,
            controller_pose,
        }))
    }

    /// Project 3D gaze direction to 2D screen coordinates
    fn project_to_screen(&self, origin: Vec3, direction: Vec3) -> Vec2 {
        // Simplified projection - in full implementation would use view/projection matrices
        // Assuming direction is normalized

        // Use FOV of ~90 degrees for Quest 3
        let fov_scale = 1.0;

        // Project to normalized device coordinates
        let x = direction.x / direction.z.abs() * fov_scale;
        let y = -direction.y / direction.z.abs() * fov_scale;

        // Convert to screen coordinates (0-1920, 0-1080 for Quest 3)
        let screen_x = (x + 1.0) * 0.5 * 1920.0;
        let screen_y = (y + 1.0) * 0.5 * 1080.0;

        Vec2::new(screen_x, screen_y)
    }
}
