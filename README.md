# 🎯 GuardianLens — Real-Time Vision AI Platform

[![Stream Vision Agents](https://img.shields.io/badge/Powered%20by-Stream%20Vision%20Agents-blue)](https://visionagents.ai)
[![Gemini Flash](https://img.shields.io/badge/LLM-Gemini%202.0%20Flash-orange)](https://ai.google.dev)
[![YOLO](https://img.shields.io/badge/Vision-YOLOv8%20Pose%20%2B%20Detect-green)](https://ultralytics.com)

## 📖 Introduction
Welcome to **GuardianLens**, a powerful, low-latency, multi-modal AI agent platform built for the **Vision Possible: Agent Protocol Hackathon**. GuardianLens is designed to watch, listen, and understand real-time video streams, making autonomous and intelligent decisions based on visual and conversational context. By leveraging Stream's Vision Agent SDK, we bring real-time edge AI directly to your browser. 

This platform moves beyond simple computer vision pipelines, incorporating true agentic reasoning to converse with users naturally about the world they are currently streaming.

## ⚠️ The Problem
In an increasingly video-centric world, standard video feeds are passive. Security cameras, fitness recordings, and daily interactions captured on video lack real-time understanding. 
- **Passive Security**: Traditional security cameras require constant human monitoring and usually only serve a forensics purpose after an event has occurred.
- **Inaccessible Coaching**: Professional fitness coaching and body positioning analysis is expensive and inaccessible to many.
- **Visual Impairment**: Visually impaired individuals struggle to understand dynamic environments around them.
- **Behavioral Analysis**: Analyzing body language (such as subtle stress queues, micro-expressions, localized resistance) usually requires expert post-analysis and cannot be evaluated instantly.

Currently, converting real-time video into actionable, low-latency intelligence is bottlenecked by complex pipelines, slow inference times, and fragmented tech stacks.

## 💡 Our Solution
**GuardianLens** transforms passive video streams into active, intelligent companions. We built a platform hosting four distinct, specialized AI agents that process live video frames, run edge-optimized machine learning models (like YOLOv8 and Moondream VLM), and utilize Gemini 2.0 Flash for blazing-fast reasoning and natural voice interaction. Our platform seamlessly integrates video, audio, and AI reasoning into a single, unified interface that operates in real-time.

## 🛠 What It Does
GuardianLens offers 4 specialized agent modes that users can switch between seamlessly based on their immediate needs:

1. 🏋️ **Sport Coach**: Acts as a personal trainer. It watches your workout in real-time, counts your reps, scores your form, and provides motivational, corrective voice coaching.
2. 🔒 **Smart Sentinel**: Turns any camera into an intelligent security system. It detects threats, monitors restricted zones, and triggers AI alerts when unauthorized or suspicious activities occur.
3. 👁️ **Accessibility Companion**: Acts as a descriptive set of eyes for the visually impaired. It narrates scenes, reads text, and provides descriptive context about the user's ever-changing surroundings.
4. 🧠 **MyBodyLanguageTranslator**: Analyzes posture, micro-expressions, and gestures to detect stress, resistance, or comfort levels, offering real-time feedback on interpersonal communication.

## 🏗 Technical Architecture

GuardianLens is built for speed and scalability, ensuring <30ms latency for real-time video processing across a globally distributed edge network.

```text
React Frontend (Vite) ←→ FastAPI Backend ←→ Stream Edge Network (<30ms)
                              ↓
                    Agent Router (by mode)
                   /     |        |      \
              YOLO   YOLO     Moondream  YOLO Pose
              Pose   Detect   VLM        + StressSignal
                \     |        |      /
                   Gemini Flash 2.0
                   (reasoning + voice)
```

### Components
- **Frontend Layer**: Built with React and Vite, utilizing the Stream Video SDK for capturing and transmitting WebRTC video to the backend. It includes dynamic UI components like the Mode Selector, VideoCall view, and the real-time Stress Gauge.
- **Backend Edge**: A Python FastAPI server that utilizes the Stream Vision Agent SDK. It acts as an agent router, directing incoming video frames and audio to the appropriate specialized pipeline.
- **AI/ML Reasoning Engine**: 
  - **YOLOv8 & YOLO Pose**: For high-speed object detection and human pose estimation (bounding boxes and skeletal tracking).
  - **Moondream VLM**: A small, efficient Vision-Language Model for fast, on-device scene understanding.
  - **Gemini 2.0 Flash**: Powers the core reasoning engine, making sense of the visual data stream, preserving context, and generating natural text/voice responses.
  - **ElevenLabs (Optional)**: Can be integrated for premium, ultra-realistic text-to-speech voice synthesis.

## 🌟 Why Use GuardianLens?
- **Real-Time Processing**: Achieves blazing-fast analysis of live video streams without buffering.
- **Multi-Modal Interaction**: Combines vision, speech, and text into a cohesive, natural agentic experience.
- **Easy Extensibility**: Easily add new agent types by creating a new processor pipeline in the backend. 
- **Ready-to-Deploy**: Comes with Docker Compose for a transparent, one-click configuration and deployment pipeline.

## ✨ Current Features
- 🚀 **Four Distinct Agent Modes**: Instantly switchalable modes tailored to different real-world use cases.
- 🎙️ **Natural Voice Interaction**: Two-way voice conversations powered by standard LLMs and TTS engines.
- ⚡ **WebRTC Video**: Ultra-low latency video streaming powered by the Stream API.
- 🐳 **Docker Containerization**: Seamless full-stack spin-up for local development or cloud deployment.

## ⚡ Quick Start Guide

### Prerequisites
- Python 3.11+
- [uv](https://github.com/astral-sh/uv) installed
- Node.js 18+
- API keys: **Stream**, **Gemini** (required) + **ElevenLabs** (optional)

### 1. Clone & Configure
```bash
git clone <repository_url>
cd vision-agent
cp backend/.env.example backend/.env
# Open backend/.env and fill in your API keys
```

### 2. Get your free Stream API Key
1. Sign up at [getstream.io](https://getstream.io)
2. Create a new project
3. Copy `API Key` and `API Secret` into `backend/.env`

### 3. Start the Backend
```bash
cd backend
uv sync
uv run python main.py
# → FastAPI running at http://localhost:8000
```

### 4. Start the Frontend
```bash
cd frontend
npm install
npm run dev
# → React app at http://localhost:5173
```

### 🐳 One-command Docker Launch
Don't want to run things manually? Use our included Docker setup:
```bash
docker-compose up --build
```
Then simply navigate to `http://localhost:5173` in your browser.

## 🔮 Future Scope
- **Custom Agent Builder**: Allow users to define their own custom triggers and rules via a drag-and-drop UI (No-code Agent generation).
- **Wearable Integration**: Sync with smartwatches and AR glasses (like Meta Ray-Bans) for a fully decentralized, first-person vision perspective.
- **Continuous Memory**: Implement a persistent vector database (e.g., Pinecone or Weaviate) so agents can remember past interactions, long-term workout history, or continuous security threats over days.
- **Mobile App**: Port the React web application to React Native across iOS and Android for native mobility.

## 🏁 Conclusion
GuardianLens is more than just a hackathon project; it's a glimpse into the future of interactive, perceptive computing. By giving artificial intelligence the ability to see and converse in real-time, we are unlocking endless possibilities in fitness, security, accessibility, and human psychology. We invite you to explore the codebase, try out the unique agents, and contribute to the future of multi-modal AI!

---
*License: MIT — Built for the Vision Possible: Agent Protocol Hackathon.*
