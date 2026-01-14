"""
Gaze Tracking Demo for Meta Quest 3/Pro

This example demonstrates hands-free browser control using gaze tracking.
Perfect for VR workstation setups where you want to keep both hands on the keyboard.

Features demonstrated:
- Head-based gaze tracking (Quest 3) / Eye tracking (Quest Pro)
- Keyboard shortcuts for interaction
- Dwell-time clicking
- Smart element prediction
- Gaze scrolling
- Visual gaze history

Requirements:
- Meta Quest 3 or Quest Pro
- Browser-use installed
- Optionally: Physical keyboard paired with Quest

Usage:
1. Put on your Quest headset
2. Run this script
3. Use Ctrl+G to toggle gaze tracking
4. Use Space or Enter to click at gaze position
5. Look at top/bottom of page to scroll
6. Use Escape to stop gaze tracking

Similar to Spaceframe but with enhanced browser automation capabilities!
"""

import asyncio
import os
from langchain_openai import ChatOpenAI
from browser_use import Agent
from browser_use.browser.browser import Browser, BrowserConfig
from browser_use.browser.context import BrowserContextConfig
from browser_use.controller.service import Controller
from browser_use.controller.gaze_actions import register_gaze_actions


async def main():
    """
    Demo: Browse a website using gaze tracking - hands-free!
    """

    # Configure browser for optimal VR experience
    browser_config = BrowserConfig(
        headless=False,  # Must be False to use with Quest browser
        disable_security=True,
    )

    # Configure browser context with optimal settings for gaze tracking
    context_config = BrowserContextConfig(
        # Larger viewport for VR displays
        browser_window_size={'width': 1920, 'height': 1080},

        # Enable element highlighting for better visibility
        highlight_elements=True,

        # Expand viewport to see more elements
        viewport_expansion=500,

        # Slower actions for comfortable gaze interaction
        wait_between_actions=1.0,
    )

    # Initialize browser
    browser = Browser(config=browser_config)

    # Initialize controller with gaze tracking actions
    controller = Controller()
    register_gaze_actions(controller.registry)

    # Initialize LLM (optional - for AI-assisted browsing)
    llm = ChatOpenAI(
        model='gpt-4o',
        api_key=os.getenv('OPENAI_API_KEY')
    )

    # Create agent with gaze tracking support
    agent = Agent(
        task="Navigate to example.com and enable gaze tracking for hands-free browsing",
        llm=llm,
        browser=browser,
        browser_context_config=context_config,
        controller=controller,
    )

    print("🚀 Starting Gaze Tracking Demo")
    print("=" * 60)
    print("📱 Open this on your Meta Quest 3/Pro browser")
    print("⌨️  Keep your hands on the keyboard")
    print("👁️  Use your head/eyes to control the pointer")
    print("=" * 60)
    print("\nKeyboard Shortcuts:")
    print("  Ctrl+G     - Toggle gaze tracking")
    print("  Space/Enter - Click at gaze position")
    print("  Escape     - Stop gaze tracking")
    print("  Ctrl+H     - Toggle gaze history")
    print("\nFeatures:")
    print("  ✓ Head tracking (Quest 3)")
    print("  ✓ Eye tracking (Quest Pro)")
    print("  ✓ Dwell-time clicking")
    print("  ✓ Smart element prediction")
    print("  ✓ Gaze scrolling")
    print("  ✓ Visual pointer")
    print("=" * 60)

    # Run the agent
    result = await agent.run()

    print("\n✅ Demo complete!")
    print(f"Result: {result}")


async def manual_gaze_demo():
    """
    Manual demo: Control gaze tracking programmatically
    """

    # Initialize browser
    browser_config = BrowserConfig(headless=False)
    browser = Browser(config=browser_config)

    # Create browser context
    context_config = BrowserContextConfig(
        browser_window_size={'width': 1920, 'height': 1080},
        highlight_elements=True,
    )

    async with await browser.new_context(config=context_config) as context:
        page = await context.get_current_page()

        # Navigate to a test page
        await page.goto('https://example.com')
        await page.wait_for_load_state()

        print("\n🌐 Page loaded: example.com")

        # Import and inject gaze tracking
        from browser_use.dom.service import DomService
        dom_service = DomService(page)
        await dom_service.inject_gaze_tracking()

        print("👁️  Gaze tracking module injected")

        # Enable gaze tracking with custom configuration
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.updateConfig({
                        pointerColor: '#00ff00',
                        pointerSize: 25,
                        dwellClickEnabled: true,
                        dwellTime: 2000,  // 2 seconds
                        gazeScrollEnabled: true,
                        smartZoomEnabled: true,
                        showGazeHistory: true,
                    });
                    window.gazeTrackerInstance.startGazeTracking();
                }
            }
        """)

        print("✅ Gaze tracking enabled with custom settings")
        print("\nConfiguration:")
        print("  Pointer: Green, 25px")
        print("  Dwell click: Enabled (2s)")
        print("  Gaze scroll: Enabled")
        print("  Smart zoom: Enabled")
        print("  History: Visible")

        print("\n👀 Move your head/eyes to control the pointer")
        print("⌨️  Press Ctrl+C to exit")

        # Keep the browser open
        try:
            await asyncio.sleep(300)  # 5 minutes demo
        except KeyboardInterrupt:
            print("\n\n🛑 Demo stopped by user")

        # Cleanup
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.stopGazeTracking();
                }
            }
        """)

        print("🔴 Gaze tracking disabled")


async def productivity_demo():
    """
    Productivity demo: Use gaze tracking for actual work
    Similar to Spaceframe workflow
    """

    print("💼 Productivity Mode: Gaze Tracking for Real Work")
    print("=" * 60)
    print("Scenario: Browse documentation while typing code")
    print("Keep hands on keyboard, navigate with gaze")
    print("=" * 60)

    browser_config = BrowserConfig(headless=False)
    browser = Browser(config=browser_config)

    context_config = BrowserContextConfig(
        browser_window_size={'width': 1920, 'height': 1080},
        highlight_elements=True,
    )

    async with await browser.new_context(config=context_config) as context:
        page = await context.get_current_page()

        # Navigate to documentation site
        await page.goto('https://docs.python.org/3/')
        await page.wait_for_load_state()

        print("\n📚 Documentation loaded")

        # Inject and configure gaze tracking
        from browser_use.dom.service import DomService
        dom_service = DomService(page)
        await dom_service.inject_gaze_tracking()

        # Productivity-optimized settings
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.updateConfig({
                        pointerColor: '#4CAF50',  // Calm green
                        pointerSize: 20,
                        pointerOpacity: 0.6,  // Less obtrusive
                        dwellClickEnabled: false,  // Manual clicking preferred for precision
                        gazeScrollSpeed: 3,  // Gentle scrolling
                        smartZoomEnabled: true,
                        elementPredictionRadius: 100,  // Tighter prediction
                        showGazeHistory: false,  // Clean workspace
                    });
                    window.gazeTrackerInstance.startGazeTracking();
                }
            }
        """)

        print("✅ Productivity mode enabled")
        print("\n🎯 Workflow:")
        print("  1. Look at links/sections to highlight them")
        print("  2. Press Space to click when ready")
        print("  3. Look at top/bottom to scroll smoothly")
        print("  4. Keep hands on keyboard for typing")
        print("\n💡 This is like Spaceframe but for web browsing!")
        print("   - Hand tracking for pointer ❌")
        print("   - Head/gaze for pointer ✅")
        print("   - Hands free for keyboard ✅")

        # Demo interaction
        print("\n⏳ Demo running for 2 minutes...")
        print("   Try navigating the docs with your gaze!")

        try:
            await asyncio.sleep(120)
        except KeyboardInterrupt:
            print("\n\n🛑 Demo stopped")

        # Cleanup
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.destroy();
                }
            }
        """)

        print("\n✅ Demo complete")


if __name__ == '__main__':
    # Choose demo mode
    import sys

    if len(sys.argv) > 1:
        mode = sys.argv[1]
    else:
        print("Select demo mode:")
        print("1. Agent Demo (AI-assisted with gaze tracking)")
        print("2. Manual Demo (Direct gaze control)")
        print("3. Productivity Demo (Workflow like Spaceframe)")

        choice = input("\nEnter choice (1-3): ").strip()
        mode = {'1': 'agent', '2': 'manual', '3': 'productivity'}.get(choice, 'manual')

    if mode == 'agent':
        asyncio.run(main())
    elif mode == 'productivity':
        asyncio.run(productivity_demo())
    else:
        asyncio.run(manual_gaze_demo())
