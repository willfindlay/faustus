# faustus: PoE Item Repricing Daemon

Do not run any python commands directly. Always use uv/uvx or the provided Makefile commands.

## Quick Start

```bash
make install-dev   # Install all dependencies
make test          # Run tests
make run           # Run the daemon
```

## Project Structure

```
faustus/
  src/
    config.py      # Config dataclass, YAML loading, validation
    item.py        # Clipboard item parsing (Note line extraction)
    pricing.py     # Discount calculation, currency chain conversion
    currency.py    # poe.ninja exchange rate fetching and caching
    window.py      # Focused window detection via PowerShell
    input.py       # Keyboard/mouse simulation (pyautogui/pyperclip)
    main.py        # Entry point, hotkey wiring, orchestration
  tests/
    test_config.py
    test_item.py
    test_pricing.py
    test_currency.py
  config.yaml      # User configuration (copy from config.yaml.example)
```

## Configuration

@config.yaml.example
