"""A period of days a skill reports on, such as the last 3 months: its exact first and last days, and when it is valid.

A period the user names relative to today, such as "the last 3 months", is
turned into dates here, by one rule, so every skill reads it the same way and
the user confirms exact dates rather than words: it ends today and starts the
same day N months earlier, or that month's last day when it is shorter (31/05
three months back from 31/08, 28/02 from 31/05). Both days are part of it. A
period can't end after today, since nothing has happened there yet, and can't
start after it ends.
"""
import argparse
from datetime import date, timedelta
import calendar
import json
import os
import sys

if not __package__:
    # Run as a script: import the package from the folder that holds it.
    sys.path.insert(0, os.path.dirname(
        os.path.dirname(os.path.realpath(__file__))))
from agentic_manager.text import display_date  # noqa: E402

OUTPUT = """Prints one line of JSON:
  start, end   the period's first and last days, as YYYY-MM-DD, for a
               script's --start and --end
  shown        the period as the user reads it, such as
               "10/08/2026 to 10/11/2026", to confirm with them
Fails with a message on stderr when the period isn't valid.
"""


def resolve(args, today):
    """{start, end, shown} of the period the command line `args` names, or
    exits with why it isn't valid."""
    if args.last_months is not None:
        try:
            start, end = last_months(args.last_months, today)
        except ValueError as error:
            raise SystemExit(str(error))
    elif args.start and args.end:
        start, end = args.start, args.end
    else:
        raise SystemExit(
            "name the period: --last-months N, or both --start and --end")
    if problem := period_problem(start, end, today):
        raise SystemExit(problem)
    return {"start": start.isoformat(), "end": end.isoformat(), "shown": shown(start, end)}


def last_months(months, today):
    """(start, end) of the last `months` months up to `today`, both days part
    of it: from the same day `months` months earlier, or that month's last day
    when it is shorter, to today."""
    if months < 1:
        raise ValueError(f"a period of {months} months must be at least 1")
    return months_before(today, months), today


def months_before(day, months):
    """The same day `months` months before `day`, or that month's last day
    when it is shorter."""
    month_index = day.year * 12 + day.month - 1 - months
    year, month = divmod(month_index, 12)
    month += 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def period_problem(start, end, today):
    """Why the period from `start` to `end`, both dates, isn't valid on
    `today`, or None: it ends after today, or starts after it ends."""
    if end > today:
        return f"the period ends on {display_date(end)}, after today, {display_date(today)}: end it today or earlier"
    if start > end:
        return f"the period starts on {display_date(start)}, after it ends, on {display_date(end)}"
    return None


def shown(start, end):
    """The period as the user reads it, such as "10/08/2026 to 10/11/2026"."""
    return f"{display_date(start)} to {display_date(end)}"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Turn the period the user names into exact days, and check it: the last N months up to "
        "today, or a first and last day they give.",
        epilog=OUTPUT, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--last-months", type=int, metavar="N",
                        help="the last N months, ending today, such as 3 for the last 3 months")
    add_period_arguments(parser, required=False)
    args = parser.parse_args(argv)
    if args.last_months is not None and (args.start or args.end):
        parser.error(
            "give either --last-months or --start and --end, not both")
    return args


def add_period_arguments(parser, required=True):
    """Adds --start and --end, the period's first and last days, to the
    command line `parser`, both `required`, or else given together."""
    with_end, with_start = ("", "") if required else (
        ", with --end", ", with --start")
    parser.add_argument("--start", type=day_argument, required=required,
                        help=f"the period's first day, as YYYY-MM-DD{with_end}")
    parser.add_argument("--end", type=day_argument, required=required,
                        help=f"the period's last day, as YYYY-MM-DD, today at the latest{with_start}")


def day_argument(text):
    """`text` as a date, if it is one as YYYY-MM-DD; else an argparse error,
    so --start and --end can use it as their type."""
    if not is_day(text.strip()):
        raise argparse.ArgumentTypeError(
            f"{text!r} must be a date as YYYY-MM-DD, such as 2026-08-10")
    return date.fromisoformat(text.strip())


def is_day(value):
    """Whether `value` is a day written as YYYY-MM-DD, and only so."""
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def days_between(start, end):
    """Every day from `start` to `end`, both as YYYY-MM-DD, in the same form."""
    return [day.isoformat() for day in days(date.fromisoformat(start), date.fromisoformat(end))]


def day_ranges(days):
    """`days`, as YYYY-MM-DD in order, as the ranges of consecutive days they
    make, "2026-09-01 to 2026-09-30, 2026-10-04": a single day alone."""
    runs = []
    for day in days:
        if runs and date.fromisoformat(day) - date.fromisoformat(runs[-1][1]) == timedelta(days=1):
            runs[-1][1] = day
        else:
            runs.append([day, day])
    return ", ".join(first if first == last else f"{first} to {last}" for first, last in runs)


def days(first, last):
    """Every day from the date `first` to the date `last`, both included, as
    dates."""
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


def calendar_weeks(start, end):
    """[[first, last]]: every calendar week, Monday to Sunday, of the period
    from `start` to `end`, as YYYY-MM-DD, the first and last clipped to it."""
    weeks, day = [], date.fromisoformat(start)
    while day <= date.fromisoformat(end):
        weeks.append(calendar_week(day.isoformat(), start, end))
        day = date.fromisoformat(weeks[-1][1]) + timedelta(days=1)
    return weeks


def calendar_week(day, start, end):
    """[first, last]: the calendar week, Monday to Sunday, of the day `day`,
    clipped to the period from `start` to `end`, all as YYYY-MM-DD."""
    monday = date.fromisoformat(
        day) - timedelta(days=date.fromisoformat(day).weekday())
    return [max(monday.isoformat(), start), min((monday + timedelta(days=6)).isoformat(), end)]


def months_of(first, last):
    """{YYYY-MM: {start, end}}: each month from `first` to `last`, its days
    within them, as YYYY-MM-DD."""
    months, day = {}, first
    while day <= last:
        following = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
        months[f"{day:%Y-%m}"] = {"start": day.isoformat(),
                                  "end": min(last, following - timedelta(days=1)).isoformat()}
        day = following
    return months


def main():
    print(json.dumps(resolve(parse_args(), date.today())))


if __name__ == "__main__":
    main()
