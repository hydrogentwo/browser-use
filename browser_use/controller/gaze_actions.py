"""
Gaze Tracking Actions for Meta Quest 3/Pro
Enables hands-free browser control using head/eye tracking
"""

import logging
from typing import Optional
from pydantic import BaseModel, Field

from browser_use.agent.views import ActionResult
from browser_use.browser.context import BrowserContext
from browser_use.dom.service import DomService

logger = logging.getLogger(__name__)


class GazeTrackingConfigAction(BaseModel):
    """Configuration for gaze tracking system"""
    pointer_size: Optional[int] = Field(default=20, description="Size of gaze pointer in pixels")
    pointer_color: Optional[str] = Field(default="#00ff00", description="Color of gaze pointer (hex)")
    pointer_opacity: Optional[float] = Field(default=0.8, description="Opacity of pointer (0.0-1.0)")
    dwell_time: Optional[int] = Field(default=1500, description="Dwell time for auto-click in milliseconds")
    dwell_click_enabled: Optional[bool] = Field(default=False, description="Enable auto-click after dwell time")
    smoothing: Optional[float] = Field(default=0.3, description="Gaze smoothing factor (0.0-1.0)")
    gaze_scroll_zone: Optional[int] = Field(default=100, description="Pixels from edge to trigger scroll")
    gaze_scroll_speed: Optional[int] = Field(default=5, description="Scroll speed in pixels per frame")
    smart_zoom_enabled: Optional[bool] = Field(default=True, description="Enable auto-zoom on small elements")
    smart_zoom_threshold: Optional[int] = Field(default=40, description="Min element size for zoom (pixels)")
    element_prediction_radius: Optional[int] = Field(default=150, description="Radius for nearby element highlighting")
    show_gaze_history: Optional[bool] = Field(default=False, description="Show gaze path visualization")
    history_duration: Optional[int] = Field(default=2000, description="Duration to show gaze history (ms)")
    selection_box_size: Optional[int] = Field(default=200, description="Size of selection box in pixels")
    selection_box_color: Optional[str] = Field(default="#ff6600", description="Color of selection box and labels (hex)")
    label_style: Optional[str] = Field(default="letters", description="Label style: 'letters' or 'numbers'")


class NoParamsAction(BaseModel):
    """Action with no parameters"""
    pass


async def enable_gaze_tracking(
    params: GazeTrackingConfigAction,
    browser: BrowserContext
) -> ActionResult:
    """
    Enable gaze tracking pointer for hands-free control.
    Works with Meta Quest 3 (head tracking) and Quest Pro (eye tracking).

    Use Ctrl+G or Space/Enter to interact while gaze tracking is active.
    """
    page = await browser.get_current_page()

    try:
        # Check if gaze tracking module is already loaded
        is_loaded = await page.evaluate("""
            () => {
                return typeof window.gazeTrackerInstance !== 'undefined';
            }
        """)

        # Inject gaze tracking module if not already loaded
        if not is_loaded:
            dom_service = DomService(page)
            success = await dom_service.inject_gaze_tracking()
            if not success:
                return ActionResult(error='Failed to load gaze tracking module')

        # Configure gaze tracking
        config = params.model_dump(exclude_none=True)
        await page.evaluate(
            """
            (config) => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.updateConfig(config);
                }
            }
            """,
            config
        )

        # Start gaze tracking
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.startGazeTracking();
                    return true;
                }
                return false;
            }
        """)

        msg = '👁️  Gaze tracking enabled. Use Space/Enter to click, Ctrl+G to toggle, Escape to stop.'
        logger.info(msg)
        return ActionResult(extracted_content=msg, include_in_memory=True)

    except Exception as e:
        error_msg = f'Failed to enable gaze tracking: {str(e)}'
        logger.error(error_msg)
        return ActionResult(error=error_msg)


async def disable_gaze_tracking(
    params: NoParamsAction,
    browser: BrowserContext
) -> ActionResult:
    """
    Disable gaze tracking pointer.
    """
    page = await browser.get_current_page()

    try:
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.stopGazeTracking();
                    return true;
                }
                return false;
            }
        """)

        msg = '🔴  Gaze tracking disabled'
        logger.info(msg)
        return ActionResult(extracted_content=msg, include_in_memory=True)

    except Exception as e:
        error_msg = f'Failed to disable gaze tracking: {str(e)}'
        logger.error(error_msg)
        return ActionResult(error=error_msg)


async def gaze_click(
    params: NoParamsAction,
    browser: BrowserContext
) -> ActionResult:
    """
    Click the element currently under gaze pointer.
    Use this action to programmatically trigger a click at the current gaze position.
    """
    page = await browser.get_current_page()

    try:
        # Get current gaze state
        state = await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    return window.gazeTrackerInstance.getState();
                }
                return null;
            }
        """)

        if not state or not state.get('isActive'):
            return ActionResult(error='Gaze tracking is not active')

        # Trigger click at gaze position
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.gazeClick();
                }
            }
        """)

        element_info = state.get('currentElement', {})
        if element_info:
            msg = f'👁️🖱️  Gaze clicked on {element_info.get("tag", "element")}'
            if element_info.get('index') is not None:
                msg += f' (index: {element_info["index"]})'
        else:
            msg = f'👁️🖱️  Gaze clicked at ({state.get("gazeX", 0):.0f}, {state.get("gazeY", 0):.0f})'

        logger.info(msg)
        return ActionResult(extracted_content=msg, include_in_memory=True)

    except Exception as e:
        error_msg = f'Failed to perform gaze click: {str(e)}'
        logger.error(error_msg)
        return ActionResult(error=error_msg)


async def get_gaze_element(
    params: NoParamsAction,
    browser: BrowserContext
) -> ActionResult:
    """
    Get information about the element currently under the gaze pointer.
    Returns element details including index, tag, and text content.
    """
    page = await browser.get_current_page()

    try:
        state = await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    return window.gazeTrackerInstance.getState();
                }
                return null;
            }
        """)

        if not state or not state.get('isActive'):
            return ActionResult(error='Gaze tracking is not active')

        element_info = state.get('currentElement')
        if element_info:
            msg = f'👁️  Gaze on: {element_info.get("tag", "unknown")}'
            if element_info.get('index') is not None:
                msg += f' (index: {element_info["index"]})'
            if element_info.get('text'):
                text = element_info['text'][:50]
                msg += f' - "{text}"'

            gaze_x = state.get('gazeX', 0)
            gaze_y = state.get('gazeY', 0)
            msg += f' at ({gaze_x:.0f}, {gaze_y:.0f})'
        else:
            gaze_x = state.get('gazeX', 0)
            gaze_y = state.get('gazeY', 0)
            msg = f'👁️  Gaze at ({gaze_x:.0f}, {gaze_y:.0f}) - no interactive element'

        logger.info(msg)
        return ActionResult(extracted_content=msg, include_in_memory=True)

    except Exception as e:
        error_msg = f'Failed to get gaze element: {str(e)}'
        logger.error(error_msg)
        return ActionResult(error=error_msg)


async def toggle_gaze_history(
    params: NoParamsAction,
    browser: BrowserContext
) -> ActionResult:
    """
    Toggle visualization of gaze history path.
    Shows where the user has been looking over the past few seconds.
    """
    page = await browser.get_current_page()

    try:
        result = await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.toggleGazeHistory();
                    return window.gazeTrackerInstance.config.showGazeHistory;
                }
                return null;
            }
        """)

        if result is None:
            return ActionResult(error='Gaze tracking is not initialized')

        status = 'enabled' if result else 'disabled'
        msg = f'👁️📊  Gaze history visualization {status}'
        logger.info(msg)
        return ActionResult(extracted_content=msg, include_in_memory=True)

    except Exception as e:
        error_msg = f'Failed to toggle gaze history: {str(e)}'
        logger.error(error_msg)
        return ActionResult(error=error_msg)


async def configure_gaze_tracking(
    params: GazeTrackingConfigAction,
    browser: BrowserContext
) -> ActionResult:
    """
    Update gaze tracking configuration without restarting.
    Allows runtime adjustment of pointer appearance and behavior.
    """
    page = await browser.get_current_page()

    try:
        config = params.model_dump(exclude_none=True)

        await page.evaluate(
            """
            (config) => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.updateConfig(config);
                    return true;
                }
                return false;
            }
            """,
            config
        )

        msg = f'⚙️  Updated gaze tracking configuration'
        logger.info(msg)
        return ActionResult(extracted_content=msg, include_in_memory=True)

    except Exception as e:
        error_msg = f'Failed to configure gaze tracking: {str(e)}'
        logger.error(error_msg)
        return ActionResult(error=error_msg)


def register_gaze_actions(registry):
    """
    Register all gaze tracking actions with the controller registry.

    Usage:
        from browser_use.controller.gaze_actions import register_gaze_actions
        register_gaze_actions(controller.registry)
    """

    registry.action(
        'Enable gaze tracking pointer for hands-free control with Meta Quest 3/Pro. '
        'Supports head tracking (Quest 3) and eye tracking (Quest Pro). '
        'Use Space/Enter to click, Ctrl+G to toggle.',
        param_model=GazeTrackingConfigAction
    )(enable_gaze_tracking)

    registry.action(
        'Disable gaze tracking pointer',
        param_model=NoParamsAction
    )(disable_gaze_tracking)

    registry.action(
        'Click the element at current gaze position',
        param_model=NoParamsAction
    )(gaze_click)

    registry.action(
        'Get information about element currently under gaze',
        param_model=NoParamsAction
    )(get_gaze_element)

    registry.action(
        'Toggle gaze history visualization path',
        param_model=NoParamsAction
    )(toggle_gaze_history)

    registry.action(
        'Update gaze tracking configuration',
        param_model=GazeTrackingConfigAction
    )(configure_gaze_tracking)

    logger.info('Gaze tracking actions registered')
