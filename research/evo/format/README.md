Learning explicit rules of a file format from a parser's accept/reject answers (FORMAT-1). See RULE.md.
Set-up: `python3 -m venv venv && venv/bin/pip install -r requirements.txt`; `cd oracle && go build -o oracle . && go test -c -fuzz=FuzzOne -o fuzz.test .`
Run: `cd py && ../venv/bin/python run.py dev OUT`, then `judge.py OUT`. OUT must not exist. The test formats (`run.py final`) are run once, after review.
