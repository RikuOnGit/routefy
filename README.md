# Routefy

**Find the most reliable route right now using real-time Finnish traffic and event data**

Routefy helps you plan journeys in Helsinki by combining:
- 🚇 Public transport routing (Digitransit)
- ⚠️ Real-time service alerts
- 🎭 Event data to predict crowding (Linked Events Helsinki)

Instead of just showing the fastest route, Routefy calculates a **reliability score** (0-100) for each option and recommends the route that's most likely to get you there on time without disruptions.

---

## Why It Matters

Traditional journey planners optimize for speed. In real life, you often care more about:
- Is this route currently disrupted?
- Is my transfer risky?
- Will I arrive during a major event (crowds)?

Routefy answers these questions with a simple reliability score and plain-language explanation.

---

## Features

- ✅ **Route reliability scoring** - 0-100 score based on alerts, transfers, delays, and events
- 🎭 **Event discovery** - Find events in Helsinki and plan routes to them
- 📊 **Transparent scoring** - See exactly why one route is better than another
- 🔄 **Demo mode** - Works offline with sample data for presentations
- 🇫🇮 **Finnish UI** - Interface in Finnish for local users

---

## Data Sources

- **Digitransit** - Public transport routing and real-time data (HSL)
- **Linked Events Helsinki** - Event information (CC BY 4.0)
- **Digitraffic** - Traffic disruptions and alerts

All data sources are open and freely available.

---

## Installation

### Prerequisites
- Python 3.10 or higher
- Git

### Steps

1. **Clone the repository**
```bash
git clone https://github.com/RikuOnGit/routefy.git
cd routefy
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env and add your Digitransit API key (optional for demo mode)
```

---

## Running Locally

### Demo Mode (No API Key Needed)

The app works out of the box with sample data:

```bash
streamlit run app.py
```

Open your browser to `http://localhost:8501`

### Live API Mode

1. Get a Digitransit API key from https://digitransit.fi/en/developers/
2. Edit `.env` and set:
   ```
   DIGITRANSIT_API_KEY=your_actual_key
   DEMO_MODE=false
   ```
3. Run the app:
   ```bash
   streamlit run app.py
   ```

---

## How Reliability Scoring Works

Each route starts with **100 points**. We apply penalties and bonuses:

### Penalties
- 🚨 Active service alert: **-20 points**
- 🚨 Severe disruption: **-35 points**
- 🔄 Each transfer: **-5 points**
- ⏱️ Short transfer margin (<4 min): **-15 points**
- 🚶 Long walk (>800m): **-8 points**
- 🚶 Very long walk (>1500m): **-15 points**
- 🎭 Event at destination: **-10 points**
- ⏰ Vehicle delays: **-8 to -25 points**

### Bonuses
- ✅ No alerts: **+5 points**
- ➡️ Direct route (no transfers): **+8 points**
- ⏱️ Long transfer margin (>10 min): **+5 points**
- 📡 Real-time data confirms on-time: **+5 points**

### Score Categories
- ✅ **90-100**: Excellent reliability
- 🟢 **75-89**: Good reliability
- 🟡 **60-74**: Moderate risk
- 🔴 **40-59**: High risk
- ❌ **0-39**: Avoid if possible

---

## Project Structure

```
routefy/
├── src/                    # Backend code
│   ├── clients/            # API clients
│   │   ├── digitransit.py  # Digitransit API
│   │   └── event_client.py # Linked Events API
│   ├── config.py           # Configuration
│   └── scoring.py          # Reliability scoring logic
├── pages/                  # Streamlit UI pages
│   ├── 1_🏠_Matkaopas.py   # Trip Copilot
│   └── 4_🎭_Etsi_tapahtumat.py  # Event Discovery
├── data/sample/            # Sample data for demo mode
├── tests/                  # Unit tests
├── app.py                  # Main entry point
└── requirements.txt        # Python dependencies
```

---

## Known Limitations

- **Demo project**: Not production-ready; intended as proof-of-concept
- **Heuristic scoring**: Reliability score is rule-based, not ML-predicted
- **Limited real-time data**: Coverage depends on operator APIs
- **Helsinki-focused**: Currently supports HSL region only

---

## Running Tests

```bash
pytest tests/
```

---

## License

MIT License - see [LICENSE](LICENSE) file

Copyright © 2026 rikuongit (GitHub)

---

## Acknowledgments

- **Digitransit** - Routing and public transport data
- **Linked Events Helsinki** - Event data (CC BY 4.0)
- **Digitraffic** - Traffic alerts and disruption data
- **Fintraffic** - For the "Vuoden liikennedatademo" challenge

---

## Contributing

This is a competition entry, but feedback and suggestions are welcome! Open an issue or submit a pull request.

---

**Made for Fintraffic's "Vuoden liikennedatademo" competition 2026**
