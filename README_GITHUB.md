# Smart Agent - Instagram Closer Bot

Multi-user Instagram automation system that acts as a sales closer agent, sending personalized DMs to grow business and generate leads.

## Features

- Multi-user support - Multiple Instagram accounts can use the system
- Automated DM sending with human-like delays
- Customizable messages per user
- Built-in safety limits (50 msgs/day default)
- REST API for easy integration
- Session persistence
- Brazilian Portuguese optimized

## Quick Start

### Local Testing

1. Install dependencies:
bash
pip install -r requirements.txt


2. Create .env file:
bash
IG_USERNAME=your_email@gmail.com
IG_PASSWORD=your_password


3. Test single message:
bash
python3 smart_agent.py


### API Server

Start the FastAPI server:
bash
uvicorn app:app --reload


Access docs at: http://localhost:8000/docs

## API Endpoints

### POST /test/send
Send test message to specific user

json
{
  "instagram_username": "your@email.com",
  "instagram_password": "password",
  "target_username": "target_profile",
  "message": "Your message here"
}


### POST /users/add
Add new user profile

json
{
  "instagram_username": "user@email.com",
  "instagram_password": "password",
  "first_message": "Custom message",
  "messages_per_day": 50
}


### POST /campaigns/run
Run campaigns for all registered users

### GET /users
List all registered users

## Deployment

### Render.com

1. Push to GitHub
2. Connect Render to your repo
3. Use render.yaml configuration
4. Deploy!

### Environment Variables

- PORT (auto-set by Render)
- PYTHON_VERSION=3.10.0

## Safety Features

- Max 50 messages per day per account
- Random delays (2-5 min between messages)
- Session persistence to avoid re-login
- Rate limiting protection

## Warning

This uses unofficial Instagram API. Use at your own risk. Account may be banned for violating Terms of Service.

## License

MIT
