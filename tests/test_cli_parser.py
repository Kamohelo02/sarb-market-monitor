from sarb_market_monitor.cli import build_parser


def test_monitor_defaults_to_three_days_and_digest_mode():
    args = build_parser().parse_args(["monitor"])
    assert (args.days, args.dry_run, args.per_alert) == (3, False, False)


def test_monitor_flags_are_parsed():
    args = build_parser().parse_args(["monitor", "--days", "120", "--dry-run", "--per-alert"])
    assert (args.days, args.dry_run, args.per_alert) == (120, True, True)
