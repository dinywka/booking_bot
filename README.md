# 📅 Telegram Booking Bot

A full-featured Telegram bot for managing bookings for salon services (haircuts, manicures, massages). The bot supports data validation, duplicate prevention, and an admin panel.

## ✨ Features

- **📝 Service Booking** — intuitive 3-step booking flow
- **⚡ Quick Time Slots** — suggest nearest available times (today/tomorrow)
- **✅ Data Validation** — phone format, datetime, name verification
- **🔒 Duplicate Prevention** — can't book the same time slot twice
- **📋 Booking Management** — view and cancel your reservations
- **🔐 Admin Panel** — view all bookings and receive notifications about new requests
- **📊 Logging** — all events saved to `bot.log`
- **🛡️ Error Handling** — reliable Telegram API interaction

## 🚀 Quick Start

### Requirements
- Python 3.9+
- pip (Python package manager)

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/telegram-booking-bot.git
cd telegram-booking-bot
```

2. **Create a virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Create `.env` file:**
```bash
touch .env
```

5. **Add your bot token and admin ID to `.env`:**
```env
BOT_TOKEN=your_telegram_bot_token_here
ADMIN_ID=123456789
```

> **How to get your bot token?**
> 1. Open [@BotFather](https://t.me/botfather) in Telegram
> 2. Press `/start` → `/newbot`
> 3. Follow the instructions
> 4. Copy the token from the message

> **How to find your Telegram ID?**
> 1. Open [@userinfobot](https://t.me/userinfobot) in Telegram
> 2. Copy your `Your user ID`

6. **Run the bot:**
```bash
python main.py
```

If everything works, you'll see:
```
INFO:__main__:Bot запущен 🚀
```

## 📖 Usage

### For Users

Write `/start` to the bot and follow the steps:

1. **Select a service** — buttons: Haircut, Manicure, Massage
2. **Enter your name** — minimum 2 characters
3. **Enter your phone** — minimum 10 digits (can include + and -)
4. **Choose time** — click a suggested slot or enter manually (`YYYY-MM-DD HH:MM`)
5. **Confirm** — verify your details and press ✅

### For Administrators

After setup, the bot uses `ADMIN_ID`. Administrators get:

- 📩 Notifications for every new booking request
- 📁 Access to **"All Bookings (Admin)"** button in main menu
- 📊 Complete list of all reservations with contact details

## 📁 Project Structure

```
telegram-booking-bot/
├── main.py                 # Main bot code
├── requirements.txt        # Python dependencies
├── .env                    # Configuration (add yourself)
├── .gitignore             # Git ignore (includes .env and data/)
├── README.md              # This file (English)
├── README_RU.md           # Russian version
├── bot.log                # Logs (created automatically)
└── data/
    └── bookings.csv       # Bookings database (created automatically)
```

## 🔧 Data Validation

The bot automatically validates:

| Field | Rules | Example |
|-------|-------|---------|
| **Name** | 2-50 characters | John |
| **Phone** | Minimum 10 digits | +1 900 123-45-67 |
| **DateTime** | Format `YYYY-MM-DD HH:MM`, future time only | 2025-10-15 15:30 |
| **Duplicates** | Can't book same time + service | — |

If validation fails, the bot will ask for re-entry.

## 📊 Data Storage

All bookings are saved in CSV format at `data/bookings.csv`:

```csv
user_id,service,name,phone,datetime
123456789,💇 Haircut,John,+1 900 123-45-67,2025-10-15 15:30
987654321,💅 Manicure,Maria,18001234567,2025-10-16 14:00
```

**Note:** For production use, consider migrating to SQLite or PostgreSQL. See "Extending" section.

## 🔐 Security

- ✅ Admin panel protected by `ADMIN_ID` verification
- ✅ All user inputs validated
- ✅ Protected against common attacks (CSV format used)
- ⚠️ Never commit `.env` to Git (already in `.gitignore`)

## 📝 Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Launch bot and main menu |
| `/book` | Jump directly to service selection |
| `/cancel` | Cancel current operation |

## 🛠️ Extending the Bot

### 1. Add More Services
```python
SERVICES = [
    "💇 Haircut", 
    "💅 Manicure", 
    "💆 Massage",
    "💄 Makeup",      # Add here
    "🧖 Spa",         # And here
    "💇‍♀️ Hair Coloring"
]
```

### 2. Migrate to SQLite Database
```python
import sqlite3

def save_booking_db(booking):
    conn = sqlite3.connect("bookings.db")
    conn.execute(
        "INSERT INTO bookings VALUES (?, ?, ?, ?, ?)",
        (booking["user_id"], booking["service"], booking["name"], 
         booking["phone"], booking["datetime"])
    )
    conn.commit()
    conn.close()
```

### 3. Add Booking Editing
```python
async def edit_callback(update, context):
    # Implement booking modification logic
    pass
```

### 4. Payment Integration
```python
# Integrate with Stripe, PayPal, or other payment systems
# Example: require payment before confirming booking
```

### 5. Send Reminders
```python
# Use APScheduler to send reminder messages 1 hour before booking
from apscheduler.schedulers.asyncio import AsyncIOScheduler
```

### 6. Multi-Language Support
```python
LANGUAGES = {
    'en': {...translations...},
    'ru': {...translations...},
    'es': {...translations...}
}
```

### 7. Availability Calendar
```python
# Show admin which time slots are available/booked
# Allow admins to set working hours
```

## 📋 Logging

All events are logged to `bot.log` and console:

```
2025-10-11 15:30:45,123 - __main__ - INFO - Bot запущен 🚀
2025-10-11 15:31:22,456 - __main__ - INFO - Booking saved: John at 2025-10-15 15:30
2025-10-11 15:32:01,789 - __main__ - INFO - Admin notification sent about new booking
```

View logs in real-time:
```bash
tail -f bot.log
```

## 🐛 Troubleshooting

**Issue:** "BOT_TOKEN not found in .env"
- **Solution:** Check that `.env` file exists in root directory and contains `BOT_TOKEN=...`

**Issue:** "ADMIN_ID from .env: 'None'"
- **Solution:** Add `ADMIN_ID=123456789` to `.env` (your Telegram ID)

**Issue:** Connection error to Telegram API
- **Solution:** Check internet connection and verify token at [@BotFather](https://t.me/botfather)

**Issue:** Buttons not working when returning from forms
- **Solution:** Make sure you're using version 2.0+ of the code

**Issue:** Bot keeps restarting
- **Solution:** Check for Python syntax errors: `python -m py_compile main.py`

## 📦 Dependencies

```
python-telegram-bot==20.0+
python-dotenv==1.0+
```

Install with:
```bash
pip install -r requirements.txt
```

## 🚀 Deployment

### Docker (Recommended)

Create `Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY .env .

CMD ["python", "main.py"]
```

Build and run:
```bash
docker build -t booking-bot .
docker run -d --name booking-bot booking-bot
```

### Cloud Platforms
- **Heroku** — free tier available (with limitations)
- **Railway** — simple deployment
- **PythonAnywhere** — hosting with web console
- **AWS/DigitalOcean** — for production use

## 📊 Performance & Scalability

**Current Limitations:**
- CSV storage suitable for ~1000 bookings
- Single-threaded bot can handle ~100 concurrent users
- No caching mechanism

**Improvements for Scale:**
- Migrate to PostgreSQL/MongoDB
- Implement Redis caching
- Use webhook instead of polling
- Add load balancing for multiple bot instances

## 📝 API Reference

### Main Functions

```python
# Load all bookings
bookings = load_bookings()

# Save new booking
save_booking({
    "user_id": "123456",
    "service": "💇 Haircut",
    "name": "John",
    "phone": "+1-900-123-4567",
    "datetime": "2025-10-15 15:30"
})

# Delete booking
delete_booking(user_id="123456", index=0)

# Validate phone
validate_phone("+1-900-123-4567")  # Returns True/False

# Validate datetime
validate_datetime("2025-10-15 15:30")  # Returns True/False

# Check if slot is booked
check_booking_exists("2025-10-15 15:30", "💇 Haircut")  # Returns True/False
```

## 📄 License

MIT License — free to use for your projects. See LICENSE file for details.

## 👨‍💼 Author

Created for demonstrating professional Telegram bot development practices.

Portfolio & Projects: [GitHub](https://github.com/yourusername)

## 💬 Support

- **Questions?** Create an [Issue](https://github.com/yourusername/telegram-booking-bot/issues)
- **Suggestions?** Submit a [Pull Request](https://github.com/yourusername/telegram-booking-bot/pulls)
- **Contact:** Telegram [@yourusername](https://t.me/yourusername)

## 🔄 Version History

| Version | Date | Changes |
|---------|------|---------|
| 2.0 | 2025-10-11 | Added validation, quick time slots, admin panel improvements |
| 1.5 | 2025-10-10 | Fixed button navigation, error handling |
| 1.0 | 2025-10-09 | Initial release |

---

**Version:** 2.0 | **Last Updated:** 2025-10-11 | **Status:** Production Ready ✅