import csv, datetime, os, shutil, sys, tempfile
from pathlib import Path

SCORES = Path(__file__).with_name('scores.csv')
HEADER = ['date', 'username', 'score', 'wave', 'start']


def readRows(report=True):
    """Yield the saved runs as dicts. A missing file has none."""
    try:
        with open(SCORES, newline='', encoding='utf-8-sig') as file:
            yield from csv.DictReader(file)
    except FileNotFoundError:
        pass
    except (OSError, UnicodeError, csv.Error) as error:
        if report:
            print(f'Could not read {SCORES}: {error}', file=sys.stderr)


def loadBest(start=1):
    """Return the best run from that wave as (score, username, day), or None."""
    best = None
    for row in readRows():
        try:
            if int(row.get('start') or 1) != start:
                continue
            score = int(row['score'])
            username, day = row['username'], row['date'].split(' ')[0]
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        if best is None or score > best[0]:
            best = score, username, day
    return best


def reachedWave():
    """Return the highest wave any saved run got to, at least 1."""
    wave = 1
    for row in readRows():
        try:
            wave = max(wave, int(row['wave']))
        except (KeyError, TypeError, ValueError):
            continue
    return wave


def lastUsername():
    """Return the name on the newest saved run, or an empty string."""
    username = ''
    # loadBest() reports an unreadable file.
    for row in readRows(report=False):
        username = row.get('username') or username
    return username


def addStartColumn():
    """Rewrite a file that has no start column, leaving it intact on failure."""
    try:
        # Only the header matters here, so bad bytes further down must not block saving.
        with open(SCORES, newline='', encoding='utf-8-sig', errors='replace') as file:
            if next(csv.reader(file), None) != HEADER[:-1]:
                return
    except FileNotFoundError:
        return
    handle, temp = tempfile.mkstemp(suffix='.tmp', dir=SCORES.parent)
    try:
        with open(handle, 'w', newline='', encoding='utf-8') as target:
            with open(SCORES, newline='', encoding='utf-8-sig') as source:
                rows = csv.reader(source)
                next(rows)
                writer = csv.writer(target, quoting=csv.QUOTE_NONNUMERIC)
                writer.writerow(HEADER)
                # Rows of any other length are malformed and keep their cells as they are.
                writer.writerows(row + [1] if len(row) == 4 else row for row in rows)
            target.flush()
            os.fsync(target.fileno())
        shutil.copymode(SCORES, temp)
        os.replace(temp, SCORES)
    finally:
        Path(temp).unlink(missing_ok=True)


def saveScore(username, score, wave, start=1):
    try:
        addStartColumn()
        with open(SCORES, 'a+b') as file:
            torn = False
            if file.tell():
                file.seek(-1, os.SEEK_END)
                torn = file.read(1) not in b'\r\n'
        with open(SCORES, 'a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file, quoting=csv.QUOTE_NONNUMERIC)
            if file.tell() == 0:
                writer.writerow(HEADER)
            elif torn:
                file.write('\r\n')
            writer.writerow([str(datetime.datetime.now()), username, score, wave, start])
    except (OSError, UnicodeError, csv.Error) as error:
        print(f'Could not save the score to {SCORES}: {error}', file=sys.stderr)
