from email.message import Message
from email.parser import BytesParser, Parser
from email.policy import DEFAULT
import argparse
import asyncio
import imaplib
import json
import logging
import os
import signal
import smtplib
import sys
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).parent / "config.yaml"


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    return _resolve_env_vars(raw)


def _resolve_env_vars(obj):
    if isinstance(obj, str):
        if obj.startswith("${") and obj.endswith("}"):
            var_name = obj[2:-1]
            env_val = os.environ.get(var_name)
            if env_val is not None:
                return env_val
            return obj
    if isinstance(obj, dict):
        return {k: _resolve_env_vars(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_env_vars(i) for i in obj]
    return obj


def setup_logging(config):
    log_cfg = config.get("logging", {})
    level = getattr(logging, log_cfg.get("level", "info").upper(), logging.INFO)
    log_file = log_cfg.get("file", "./logs/bot.log")
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logging.getLogger("email-intelligence-bot")


def _resolve_config():
    config = load_config()
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip())
    return config


def cmd_start(args):
    config = _resolve_config()
    logger = setup_logging(config)
    polling_interval = config.get("polling", {}).get("interval_seconds", 300)
    imap_cfg = config.get("imap", {})
    polling_cfg = config.get("polling", {})

    async def _run():
        # 1. Initialize cache
        from core.cache import EmailCache
        cache = EmailCache()
        await cache.initialize()
        logger.info("EmailCache initialized")

        # 2. Create and start PollingService with cache wired in
        from core.polling_service import PollingService
        svc = PollingService(imap_cfg, polling_cfg)
        svc.cache = cache

        # NEW-I1: Wire EmailProcessor into the pipeline
        from core.engine import EmailProcessor
        from core.nlp_analyzer import NLPAnalyzer
        from core.output_formatter import OutputFormatter

        claude_cfg = config.get("claude", {})
        processor = EmailProcessor(
            cache=cache,
            nlp_analyzer=NLPAnalyzer(claude_config=claude_cfg),
            output_formatter=OutputFormatter(),
        )

        async def _on_emails(raw_emails):
            logger.info("Received %d emails from poll cycle", len(raw_emails))
            results = await processor.process_raw_emails(raw_emails)
            logger.info("Processed %d emails: %d passed dedup pipeline", len(raw_emails), len(results))

        # 3. Run polling loop with graceful shutdown via signal handlers
        stop_event = asyncio.Event()

        def _handle_signal(sig):
            logger.info("Received signal %s, initiating shutdown...", sig)
            stop_event.set()
            svc.stop()

        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, _handle_signal, sig)
            except NotImplementedError:
                pass

        logger.info("Starting Email Intelligence Bot (poll interval: %ds)", polling_cfg.get("interval_seconds", 300))

        # Run the service's internal polling loop concurrently
        poll_task = asyncio.create_task(svc.start(_on_emails))

        # Wait until shutdown signal or timeout
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=polling_interval * 10)
        except (asyncio.TimeoutError, KeyboardInterrupt):
            logger.info("Poll loop ended")

        svc.stop()
        poll_task.cancel()
        try:
            await poll_task
        except asyncio.CancelledError:
            pass

        # Clean up IMAP connection if still open
        await cache.cleanup_expired()
        logger.info("Email Intelligence Bot shut down gracefully")

    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_run())
    finally:
        tasks = [t for t in asyncio.all_tasks(loop) if t is not asyncio.current_task()]
        if tasks:
            for task in tasks:
                task.cancel()
            loop.run_until_complete(asyncio.gather(*tasks, return_exceptions=True))
        loop.run_until_complete(loop.shutdown_default_executor())
        loop.close()


def cmd_analyze(args):
    config = _resolve_config()
    logger = setup_logging(config)

    if args.email_file:
        with open(args.email_file, "r", encoding="utf-8") as f:
            raw_content = f.read()
    elif args.email_id:
        logger.info("Fetching email %s via IMAP...", args.email_id)
        raw_content = "<mock IMAP fetch content>"
    else:
        print(args.analyze.get_help())
        return

    claude_cfg = config.get("claude", {})
    api_key = claude_cfg.get("api_key", "")
    if not api_key or api_key.startswith("${"):
        logger.warning("CLAUDE_API_KEY is not configured. Analysis will use mock mode.")

    from core.email_parser import parse_email

    parsed = parse_email(raw_content)
    print(f"From: {parsed.get('from', 'unknown')}")
    print(f"To: {parsed.get('to', 'unknown')}")
    print(f"Subject: {parsed.get('subject', 'unknown')}")
    print(f"Date: {parsed.get('date', 'unknown')}")
    print(f"Priority: {parsed.get('priority', 'normal')}")
    print(f"Has @mentions: {bool(parsed.get('mentions', []))}")
    print(f"Mentions: {parsed.get('mentions', [])}")
    if parsed.get("body"):
        print(f"\nBody preview:\n{parsed['body'][:500]}")


class TestConnection:
    @staticmethod
    def test_imap(host, port, username, password):
        try:
            conn = imaplib.IMAP4_SSL(host, port)
            conn.login(username, password)
            conn.select("INBOX")
            conn.logout()
            return True, "IMAP connection successful"
        except imaplib.IMAP4.error as exc:
            return False, f"IMAP error: {exc}"
        except Exception as exc:
            return False, f"IMAP connection failed: {exc}"

    @staticmethod
    def test_smtp(host, port, username, password):
        try:
            with smtplib.SMTP_SSL(host, port) as server:
                server.login(username, password)
            return True, "SMTP connection successful"
        except smtplib.SMTPAuthenticationError as exc:
            return False, f"SMTP auth error: {exc}"
        except Exception as exc:
            return False, f"SMTP connection failed: {exc}"


def cmd_test_connection(args):
    config = _resolve_config()

    results = []
    check_imap = args.imap or (not args.smtp and not args.claude)
    check_smtp = args.smtp or (not args.imap and not args.claude)
    check_claude = args.claude or (not args.imap and not args.smtp)

    if check_imap:
        imap_cfg = config.get("imap", {})
        ok, msg = TestConnection.test_imap(
            imap_cfg["server"],
            imap_cfg["port"],
            os.environ.get("IMAP_USERNAME", ""),
            os.environ.get("IMAP_PASSWORD", ""),
        )
        results.append(("IMAP", ok, msg))

    if check_smtp:
        smtp_cfg = config.get("smtp", {})
        ok, msg = TestConnection.test_smtp(
            smtp_cfg["server"],
            smtp_cfg["port"],
            os.environ.get("SMTP_USERNAME", ""),
            os.environ.get("SMTP_PASSWORD", ""),
        )
        results.append(("SMTP", ok, msg))

    if check_claude:
        api_key = config.get("claude", {}).get("api_key", "")
        if not api_key or api_key.startswith("${"):
            results.append(("Claude API", False, "CLAUDE_API_KEY is not configured"))
        else:
            try:
                import anthropic
                client = anthropic.Anthropic(api_key=api_key)
                msg = client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=1,
                    messages=[{"role": "user", "content": "hi"}],
                )
                results.append(("Claude API", True, f"OK (model: {msg.model})"))
            except Exception as exc:
                results.append(("Claude API", False, str(exc)))

    ok_all = True
    for service, ok, msg in results:
        status = "OK" if ok else "FAIL"
        print(f"[{status}] {service}: {msg}")
        if not ok:
            ok_all = False
    return 0 if ok_all else 1


def cmd_config(args):
    config = _resolve_config()
    action = args.config_action if hasattr(args, "config_action") and args.config_action else "view"

    if action == "view":
        print(json.dumps(config, indent=2, ensure_ascii=False))
    elif action == "update":
        import copy
        updated = copy.deepcopy(config)
        path_parts = args.path.split(".") if args.path else []
        target = updated
        for part in path_parts[:-1]:
            target = target[part]
        target[path_parts[-1]] = yaml.safe_load(args.value) if args.value else args.value
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            yaml.dump(updated, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
        print(f"Config updated: {args.path} = {args.value}")


def main():
    parser = argparse.ArgumentParser(
        prog="email-intelligence-bot",
        description="Email Intelligence Bot — AI-powered email analysis and delivery",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    start_parser = subparsers.add_parser("start", help="Start polling service (async)")
    start_parser.set_defaults(func=cmd_start)

    analyze_parser = subparsers.add_parser("analyze", help="Analyze a single email")
    analyze_parser.add_argument("--email-file", "-f", help="Path to raw email file (.eml)")
    analyze_parser.add_argument("--email-id", "-i", help="IMAP email ID to fetch")
    analyze_parser.set_defaults(func=cmd_analyze)

    test_parser = subparsers.add_parser("test-connection", help="Test IMAP/SMTP/Claude connections")
    test_parser.add_argument("--imap", action="store_true", help="Test only IMAP")
    test_parser.add_argument("--smtp", action="store_true", help="Test only SMTP")
    test_parser.add_argument("--claude", action="store_true", help="Test only Claude API")
    test_parser.set_defaults(func=cmd_test_connection)

    config_parser = subparsers.add_parser("config", help="View or update configuration")
    config_parser.add_argument("config_action", nargs="?", default="view", choices=["view", "update"])
    config_parser.add_argument("--path", "-p", help="Config path for update (dot-separated)")
    config_parser.add_argument("--value", "-v", help="New value for config update")
    config_parser.set_defaults(func=cmd_config)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    exit_code = args.func(args)
    if exit_code is not None and exit_code != 0:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
