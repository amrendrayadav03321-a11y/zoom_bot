# ☁️ Cloud Deployment Guide for Zoom Bot

Deploy your Zoom Auto-Attendee Bot to the Cloud so it runs 24/7. 
Once deployed, you can access your bot from your **iPhone / Android phone from anywhere in the world**, even if your laptop is completely powered off!

---

## Option 1: Free Deployment on Render.com (Recommended)

1. **Upload Project to GitHub**:
   - Create a free GitHub repository (e.g. `zoom-student-bot`).
   - Push all files from `/Users/satyaayadav/.gemini/antigravity/scratch/zoom_bot` to your GitHub repo.

2. **Create Account on Render**:
   - Go to [render.com](https://render.com) and sign up for free.

3. **Deploy Web Service**:
   - Click **New +** -> **Web Service**.
   - Connect your GitHub repository `zoom-student-bot`.
   - Select **Runtime: Docker** (Render will automatically detect `Dockerfile`).
   - Select **Instance Type: Free**.
   - Click **Create Web Service**.

4. **Access your Phone App URL**:
   - Render will generate an HTTPS URL for your bot, e.g.:
     `https://zoom-student-bot.onrender.com`
   - Open this URL on your **iPhone / Android** phone to join Zoom classes from anywhere!

---

## Option 2: Deployment on Railway.app / Koyeb

1. Go to [railway.app](https://railway.app).
2. Click **New Project** -> **Deploy from GitHub repo**.
3. Select your repository. Railway automatically reads the `Dockerfile` and builds the service.
4. Click **Generate Domain** to get a public URL for your phone!
