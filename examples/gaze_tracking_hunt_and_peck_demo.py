"""
Gaze Tracking with Hunt-and-Peck Demo for Meta Quest 3/Pro

Demonstrates the new hunt-and-peck and vimium-style navigation features
that enable fully keyboard-driven browser control with gaze tracking.

New Features Demonstrated:
- F key quick press to label all elements
- F key hold to show gaze-following selection box
- Letter-based element clicking (hunt-and-peck)
- Vimium-style keyboard navigation (j/k/d/u/gg/G)
- Space key to toggle between modes

Perfect for VR productivity workflows!
"""

import asyncio
import os
from langchain_openai import ChatOpenAI
from browser_use import Agent
from browser_use.browser.browser import Browser, BrowserConfig
from browser_use.browser.context import BrowserContextConfig
from browser_use.controller.service import Controller
from browser_use.controller.gaze_actions import register_gaze_actions


async def hunt_and_peck_demo():
    """
    Demo: Hunt-and-peck element labeling with gaze tracking
    """

    print("🎯 Hunt-and-Peck Mode Demo")
    print("=" * 60)
    print("This demo shows how to use F key for keyboard-driven")
    print("element selection with gaze tracking.")
    print("=" * 60)

    browser_config = BrowserConfig(headless=False)
    browser = Browser(config=browser_config)

    context_config = BrowserContextConfig(
        browser_window_size={'width': 1920, 'height': 1080},
        highlight_elements=True,
    )

    async with await browser.new_context(config=context_config) as context:
        page = await context.get_current_page()

        # Navigate to a page with many links
        await page.goto('https://news.ycombinator.com')
        await page.wait_for_load_state()

        print("\n📰 Hacker News loaded")

        # Inject and configure gaze tracking
        from browser_use.dom.service import DomService
        dom_service = DomService(page)
        await dom_service.inject_gaze_tracking()

        # Configure with optimized hunt-and-peck settings
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.updateConfig({
                        pointerColor: '#00ff00',
                        selectionBoxSize: 250,
                        selectionBoxColor: '#ff6600',
                        labelStyle: 'letters'
                    });
                    window.gazeTrackerInstance.startGazeTracking();
                }
            }
        """)

        print("✅ Gaze tracking with hunt-and-peck enabled")
        print("\n📖 Instructions:")
        print("=" * 60)
        print("Method 1: Quick Label (F tap)")
        print("  1. Tap F quickly")
        print("  2. All links are labeled with letters")
        print("  3. Press letter to click link")
        print()
        print("Method 2: Gaze Selection Box (F hold)")
        print("  1. Press and hold F")
        print("  2. Move your head/eyes to desired area")
        print("  3. Release F")
        print("  4. Only elements in box are labeled")
        print("  5. Press letter to click")
        print()
        print("Vimium Mode:")
        print("  1. After labeling, press Space")
        print("  2. Use j/k to scroll, d/u for half page")
        print("  3. Press gg to go to top, G for bottom")
        print("  4. Press Space again to exit")
        print("=" * 60)

        print("\n⏳ Demo running for 3 minutes...")
        print("   Try the hunt-and-peck features!")

        try:
            await asyncio.sleep(180)
        except KeyboardInterrupt:
            print("\n\n🛑 Demo stopped")

        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.destroy();
                }
            }
        """)

        print("\n✅ Demo complete")


async def vimium_workflow_demo():
    """
    Demo: Vimium-style workflow for reading and navigation
    """

    print("📚 Vimium Workflow Demo")
    print("=" * 60)
    print("Perfect workflow for reading articles with VR")
    print("=" * 60)

    browser_config = BrowserConfig(headless=False)
    browser = Browser(config=browser_config)

    context_config = BrowserContextConfig(
        browser_window_size={'width': 1920, 'height': 1080},
        highlight_elements=True,
    )

    async with await browser.new_context(config=context_config) as context:
        page = await context.get_current_page()

        # Navigate to an article
        await page.goto('https://en.wikipedia.org/wiki/Virtual_reality')
        await page.wait_for_load_state()

        print("\n📖 Wikipedia article loaded")

        # Inject gaze tracking
        from browser_use.dom.service import DomService
        dom_service = DomService(page)
        await dom_service.inject_gaze_tracking()

        # Start gaze tracking
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.startGazeTracking();
                }
            }
        """)

        print("✅ Gaze tracking enabled")
        print("\n📖 Reading Workflow:")
        print("=" * 60)
        print("1. Tap F to see available links")
        print("2. Press Space to enter vimium mode")
        print("3. Read and scroll with keyboard:")
        print("   - j: scroll down a bit")
        print("   - k: scroll up a bit")
        print("   - d: scroll down half page")
        print("   - u: scroll up half page")
        print("4. See an interesting link?")
        print("   - Press Escape to exit vimium mode")
        print("   - Tap F to label links")
        print("   - Press letter to click")
        print("5. Keep hands on keyboard throughout!")
        print("=" * 60)

        print("\n⏳ Demo running for 3 minutes...")

        try:
            await asyncio.sleep(180)
        except KeyboardInterrupt:
            print("\n\n🛑 Demo stopped")

        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.destroy();
                }
            }
        """)

        print("\n✅ Demo complete")


async def agent_with_hunt_and_peck():
    """
    Demo: AI agent using gaze tracking with hunt-and-peck
    """

    print("🤖 AI Agent with Hunt-and-Peck Demo")
    print("=" * 60)

    browser_config = BrowserConfig(headless=False)
    browser = Browser(config=browser_config)

    context_config = BrowserContextConfig(
        browser_window_size={'width': 1920, 'height': 1080},
        highlight_elements=True,
    )

    # Initialize controller with gaze actions
    controller = Controller()
    register_gaze_actions(controller.registry)

    # Initialize LLM
    llm = ChatOpenAI(
        model='gpt-4o',
        api_key=os.getenv('OPENAI_API_KEY')
    )

    # Create agent
    agent = Agent(
        task="""
        Navigate to GitHub trending page and enable gaze tracking with hunt-and-peck features.

        Configure gaze tracking with:
        - Orange selection box (250px)
        - Letter-based labeling

        The user will use F key to label elements and explore the trending repositories.
        """,
        llm=llm,
        browser=browser,
        browser_context_config=context_config,
        controller=controller,
    )

    print("\n🚀 Starting AI agent...")
    print("   Agent will navigate and enable gaze tracking")
    print("   Then you can use hunt-and-peck features manually")

    result = await agent.run()

    print(f"\n✅ Agent complete: {result}")


async def complete_feature_showcase():
    """
    Complete showcase of all new features
    """

    print("🌟 Complete Feature Showcase")
    print("=" * 60)
    print("Demonstrating ALL gaze tracking features:")
    print("  ✓ Gaze pointer")
    print("  ✓ Hunt-and-peck labeling (F key)")
    print("  ✓ Selection box (F hold)")
    print("  ✓ Vimium navigation (j/k/d/u/gg/G)")
    print("  ✓ Mode switching (Space)")
    print("=" * 60)

    browser_config = BrowserConfig(headless=False)
    browser = Browser(config=browser_config)

    context_config = BrowserContextConfig(
        browser_window_size={'width': 1920, 'height': 1080},
        highlight_elements=True,
    )

    async with await browser.new_context(config=context_config) as context:
        page = await context.get_current_page()

        # Navigate to example site
        await page.goto('https://example.com')
        await page.wait_for_load_state()

        print("\n🌐 Page loaded")

        # Inject gaze tracking
        from browser_use.dom.service import DomService
        dom_service = DomService(page)
        await dom_service.inject_gaze_tracking()

        # Configure with all features
        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.updateConfig({
                        // Pointer
                        pointerColor: '#00ff00',
                        pointerSize: 25,
                        pointerOpacity: 0.8,

                        // Hunt and peck
                        selectionBoxSize: 200,
                        selectionBoxColor: '#ff6600',
                        labelStyle: 'letters',

                        // Smart features
                        dwellClickEnabled: false,
                        gazeScrollSpeed: 5,
                        smartZoomEnabled: true,
                        showGazeHistory: true,
                    });
                    window.gazeTrackerInstance.startGazeTracking();
                }
            }
        """)

        print("✅ All features enabled!")
        print("\n🎮 Quick Reference Card:")
        print("=" * 60)
        print("GAZE CONTROLS:")
        print("  • Move head/eyes to move pointer")
        print("  • Ctrl+G: Toggle gaze tracking")
        print("  • Ctrl+H: Toggle gaze history trail")
        print()
        print("HUNT-AND-PECK (F KEY):")
        print("  • F (tap): Label all elements")
        print("  • F (hold): Show selection box, release to label")
        print("  • a-z: Click labeled element")
        print()
        print("VIMIUM MODE:")
        print("  • Space: Enter vimium mode")
        print("  • j/k: Scroll down/up")
        print("  • d/u: Half page down/up")
        print("  • gg: Top of page")
        print("  • G: Bottom of page")
        print("  • Space/Esc: Exit vimium mode")
        print()
        print("OTHER:")
        print("  • Enter: Click at gaze (normal mode)")
        print("  • Escape: Exit current mode / stop tracking")
        print("=" * 60)

        print("\n⏳ Explore all features! (Ctrl+C to exit)")

        try:
            await asyncio.sleep(600)  # 10 minutes
        except KeyboardInterrupt:
            print("\n\n🛑 Demo stopped")

        await page.evaluate("""
            () => {
                if (window.gazeTrackerInstance) {
                    window.gazeTrackerInstance.destroy();
                }
            }
        """)

        print("\n✅ Showcase complete!")


if __name__ == '__main__':
    import sys

    print("╔════════════════════════════════════════════════════════════╗")
    print("║  GAZE TRACKING WITH HUNT-AND-PECK                          ║")
    print("║  Meta Quest 3/Pro VR Workstation                           ║")
    print("╚════════════════════════════════════════════════════════════╝")
    print()

    if len(sys.argv) > 1:
        mode = sys.argv[1]
    else:
        print("Select demo mode:")
        print("1. Hunt-and-Peck Demo (F key labeling)")
        print("2. Vimium Workflow Demo (keyboard scrolling)")
        print("3. AI Agent Demo (automated setup)")
        print("4. Complete Feature Showcase (all features)")

        choice = input("\nEnter choice (1-4): ").strip()
        mode = {'1': 'huntpeck', '2': 'vimium', '3': 'agent', '4': 'showcase'}.get(choice, 'showcase')

    if mode == 'huntpeck':
        asyncio.run(hunt_and_peck_demo())
    elif mode == 'vimium':
        asyncio.run(vimium_workflow_demo())
    elif mode == 'agent':
        asyncio.run(agent_with_hunt_and_peck())
    else:
        asyncio.run(complete_feature_showcase())
