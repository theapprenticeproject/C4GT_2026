# TAP Buddy - Native GovTech Learning App

**Issue:** [#1 - Native GovTech Learning App for Public Education Systems](https://github.com/theapprenticeproject/C4GT_2026/issues/1)

**Contributor:** Noaman Akhtar ([@Noaman-Akhtar](https://github.com/Noaman-Akhtar))

**Proposal Doc:** https://docs.google.com/document/d/1sD8qle5rOl09TcZebYINfF7RzrDnVDyA6ZPF1S_J3qU/edit?usp=sharing

**Demo Video:** https://youtube.com/shorts/N9L6miAYUg0?si=h__TMux4Pchlx1Kb

**Prototype Repository:** https://github.com/Noaman-Akhtar/Tap-buddy

---

## Overview

A native Android application for TAP Buddy - an AI-powered learning platform by The Apprentice Project. The prototype establishes the full app scaffold, navigation architecture, reusable component library, and state management patterns that the production app will build on.

## What is Built

| Screen | Description |
| :--- | :--- |
| Onboarding | 3-slide animated carousel with Skip/Next/Get Started |
| Login | Phone number input with simulated Frappe auth point |
| Home | Personalized greeting, streak badge, progress bars, course grid |
| Learn | Unit list with filter pills, rigor badges, per-unit progress |
| Chat | AI Tutor with message bubbles, typing indicator, keyboard-aware input |
| Progress | Stats grid, per-course breakdown, achievements carousel |
| Profile | User info, settings menu, notification toggle, logout |

## Tech Stack

| Component | Tool |
| :--- | :--- |
| Framework | React Native (Expo SDK 53) |
| Navigation | expo-router (file-based) |
| State | Zustand |
| Local DB | expo-sqlite |
| Connectivity | @react-native-community/netinfo |
| Styling | React Native StyleSheet + NativeWind |

## How to Run

```bash
git clone https://github.com/Noaman-Akhtar/Tap-buddy.git
cd Tap-buddy/tap-buddy-mvp
npm install
npx expo start --clear
# Scan QR in Expo Go on Android
```

## See Also

- [Full Proposal](./PROPOSAL.md)
