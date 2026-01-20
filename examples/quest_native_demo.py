"""
Native Quest Gaze Tracking Demo

Demonstrates using the native Quest application with browser-use.

The native app runs on Quest hardware and communicates with this Python
backend via WebSocket for real-time gaze tracking and element interaction.

Requirements:
- Native Quest app installed on Quest (see native-quest/README.md)
- Quest and PC on same network
- config.json configured with PC's IP address

Usage:
    python examples/quest_native_demo.py
"""

import asyncio
import os
from browser_use import Browser, Agent
from browser_use.browser.context import BrowserContextConfig
from browser_use.quest_server import QuestServer
from langchain_openai import ChatOpenAI


async def simple_quest_demo():
    """
    Simple demo: Just start server and browse manually with Quest
    """
    print("🎮 Native Quest Demo - Simple Mode")
    print("=" * 60)
    print("1. Make sure Quest app is installed")
    print("2. Configure config.json with your PC's IP")
    print("3. Launch app on Quest")
    print("4. Use gaze to browse!")
    print("=" * 60)

    browser = Browser()

    async with await browser.new_context() as context:
        # Navigate to example page
        page = await context.get_current_page()
        await page.goto('https://news.ycombinator.com')
        await page.wait_for_load_state()

        print("\n📰 Hacker News loaded")
        print("🚀 Starting Quest server...")

        # Start Quest server
        server = QuestServer(context)

        try:
            await server.start()
        except KeyboardInterrupt:
            print("\n\n🛑 Server stopped")
            server.stop()


async def agent_with_quest():
    """
    Advanced demo: AI agent controlled via Quest gaze tracking
    """
    print("🤖 Native Quest Demo - AI Agent Mode")
    print("=" * 60)

    # Initialize LLM
    llm = ChatOpenAI(
        model='gpt-4o',
        api_key=os.getenv('OPENAI_API_KEY')
    )

    # Configure browser for Quest
    context_config = BrowserContextConfig(
        browser_window_size={'width': 1920, 'height': 1080},
        highlight_elements=True,
    )

    browser = Browser()

    async with await browser.new_context(config=context_config) as context:
        # Create agent
        agent = Agent(
            task="""
            Navigate to GitHub trending repositories and explore the top projects.
            The user will control navigation using Quest gaze tracking.
            """,
            llm=llm,
            browser_context=context,
        )

        # Start Quest server in background
        print("🚀 Starting Quest server...")
        server = QuestServer(context)
        server_task = asyncio.create_task(server.start())

        print("🤖 Starting AI agent...")

        try:
            # Run agent
            result = await agent.run()
            print(f"\n✅ Agent complete: {result}")

        except KeyboardInterrupt:
            print("\n\n🛑 Stopped by user")
        finally:
            server.stop()
            server_task.cancel()


async def multi_page_quest_demo():
    """
    Demo: Browse multiple pages with Quest gaze tracking
    """
    print("📚 Native Quest Demo - Multi-Page Mode")
    print("=" * 60)

    browser = Browser()

    async with await browser.new_context() as context:
        # Start Quest server
        server = QuestServer(context, port=8765)
        server_task = asyncio.create_task(server.start())

        print("🚀 Quest server started")
        print("📱 Connect your Quest app now...")

        # Wait for client connection
        await asyncio.sleep(3)

        # Navigate to first page
        page = await context.get_current_page()

        pages = [
            ("Wikipedia", "https://en.wikipedia.org/wiki/Virtual_reality"),
            ("GitHub", "https://github.com/trending"),
            ("Hacker News", "https://news.ycombinator.com"),
        ]

        for name, url in pages:
            print(f"\n📖 Loading: {name}")
            await page.goto(url)
            await page.wait_for_load_state()

            # Broadcast updated elements to Quest
            await server.broadcast_elements()

            print(f"✅ {name} ready for Quest navigation")
            print("Use your Quest to explore, then press Enter for next page...")

            await asyncio.sleep(30)  # 30 seconds per page

        print("\n✅ Demo complete!")
        server.stop()
        server_task.cancel()


if __name__ == '__main__':
    import sys

    print("╔════════════════════════════════════════════════════════════╗")
    print("║  NATIVE QUEST GAZE TRACKING DEMO                           ║")
    print("║  Low-latency OpenXR-based browser control                  ║")
    print("╚════════════════════════════════════════════════════════════╝")
    print()

    if len(sys.argv) > 1:
        mode = sys.argv[1]
    else:
        print("Select demo mode:")
        print("1. Simple Demo (manual browsing)")
        print("2. AI Agent Demo (automated + gaze control)")
        print("3. Multi-Page Demo (page tour)")

        choice = input("\nEnter choice (1-3): ").strip()
        mode = {'1': 'simple', '2': 'agent', '3': 'multi'}.get(choice, 'simple')

    if mode == 'agent':
        asyncio.run(agent_with_quest())
    elif mode == 'multi':
        asyncio.run(multi_page_quest_demo())
    else:
        asyncio.run(simple_quest_demo())
