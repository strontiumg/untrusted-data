# untrusted-data

Agent Skill + zero-dependency Python 3.9+ utility to sanitize ANSI/bidi control characters (Trojan Source), wrap untrusted external bytes in inert delimited blocks, and emit advisory prompt-injection warnings.

## Install

```bash
git clone https://github.com/strontiumg/untrusted-data
cd untrusted-data
./install.sh
```

## Quick Use

```bash
python3 scripts/untrusted_data.py wrap fetched.txt --source "web:example.com"
python3 -m unittest discover -s tests
```

## License

MIT
