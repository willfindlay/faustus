# faustus

Semiautomatic item repricing daemon for Path of Exile 1 and Path of Exile 2
merchant tabs.

Hover over a priced item in your stash tab, press F2, and faustus reads the
current price, applies a configurable discount, and types the new price into the
repricing dialog. When an item reaches the lowest possible price in the lowest
currency, it ctrl-left-clicks to move the item into your inventory instead.

Inspired by [poemarcut](https://github.com/cdrg/poemarcut). faustus differs in
a few ways: no GUI (configured via a single YAML file), one keybinding for the
entire reprice flow instead of separate copy/calculate/paste steps, and
automatic game detection so it only fires when PoE is the focused window.

## How it works

Each press of F2 (configurable):

1. Detects whether Path of Exile or Path of Exile 2 is the focused window
2. Copies item info via Ctrl+C and parses the price from the Note line
3. Computes a discounted price (`floor(price * 0.85)` by default)
4. If the price can go lower: right-clicks to open the price dialog, types the
   new price, changes the currency if needed, and confirms
5. If the price has bottomed out (1 of the lowest currency): ctrl-left-clicks
   to move the item to your inventory

When a price drops below 1 in the current currency, faustus converts to the
next currency down using live exchange rates from
[poe.ninja](https://poe.ninja).

Currency chains:
- PoE1: mirror &rarr; divine &rarr; chaos
- PoE2: mirror &rarr; divine &rarr; chaos &rarr; exalted

## Requirements

- Windows (runs natively, deployed from WSL2 via `deploy-windows.sh`)
- Python 3.11+
- [uv](https://docs.astral.sh/uv/)

## Setup

```bash
# Clone and install
git clone https://github.com/willfindlay/faustus.git
cd faustus
cp config.yaml.example config.yaml
# Edit config.yaml with your league names

# Deploy to Windows
make deploy

# Or run directly (from Windows)
uv sync
uv run faustus
```

## Configuration

```yaml
# League names for poe.ninja exchange rate lookups
poe1_league: "Mirage"
poe2_league: "Vaal"

# Price multiplier per keypress (0.85 = 15% off each time)
discount: 0.85

# Hotkey to trigger reprice (only fires when PoE is focused)
hotkey: "f2"

# Timing delays in seconds (tune if actions are too fast/slow)
timing:
  post_copy_delay: 0.25
  post_rightclick_delay: 0.3
  post_tab_delay: 0.6
  type_interval: 0.05
  action_delay_min: 0.1
  action_delay_max: 0.25
```

## Development

```bash
make install-dev   # Install all dependencies including dev tools
make test          # Run tests
make check         # Lint + type-check + tests
make debug         # Run with debug logging
```

## Credits

- [poemarcut](https://github.com/cdrg/poemarcut) by cdrg for the original
  repricing concept and currency conversion approach
- [poe.ninja](https://poe.ninja) for currency exchange rate data

## License

MIT
