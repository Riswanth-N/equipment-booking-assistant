# 🎬 CineBook – Film Production Studio Booking Assistant

CineBook is an AI-powered film production studio booking assistant built with Streamlit. It allows users to check studio resource availability, create reservations, view bookings, reschedule reservations, and cancel them through natural-language conversations.

## Features

- **Natural-language booking:** Interact with the assistant using everyday language.
- **Availability checking:** Check resource availability using actual database records.
- **Create reservations:** Book studio resources for specific dates and times.
- **Manage reservations:** View, modify, and cancel existing bookings.
- **Conflict prevention:** Prevent overlapping reservations.
- **Live dashboard:** View available studio resources and reservation details.

## Studio Resources

- Film Shooting Studio
- Green Screen Studio
- Sound Recording Booth
- Video Editing Suite
- Lighting & Grip Room

## Technology Stack

- Python
- Streamlit
- Groq API (LLM tool calling)
- SQLAlchemy
- PostgreSQL (Neon)
- Pandas

## Installation and Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/Riswanth-N/equipment-booking-assistant.git
   cd equipment-booking-assistant
   ```

2. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

3. Activate it on Windows:

   ```bash
   venv\Scripts\activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Create a `.env` file in the project directory:

   ```env
   GROQ_API_KEY=your_groq_api_key
   GROQ_MODEL=openai/gpt-oss-120b
   DATABASE_URL=your_postgresql_connection_string
   ```

6. Run the application:

   ```bash
   streamlit run app.py
   ```

## Example Requests

- Is the Film Shooting Studio available tomorrow from 10 AM to 12 PM?
- Book the Green Screen Studio on 2026-12-14 from 2 PM to 4 PM.
- Show my reservations.
- Cancel booking 3.

## Database and Booking Safety

CineBook uses database-backed booking operations. Availability checks and reservation changes are validated against stored records to prevent overlapping reservations.

## Author

**Riswanth N**

GitHub: https://github.com/Riswanth-N