# ANGAZA — Landing Page: Termux Installation Guide

This guide explains how to run the ANGAZA landing page (`apps/shopper-pwa`) on Termux.

**Note:** `ANGAZA-LANDING-FINAL.zip` and the standalone `Angaza landing page - Angaza — Landing page.html` have been removed from the repository. The canonical source is `frontend/apps/shopper-pwa/`.

## 1. Prerequisites (one-time)

```bash
pkg update && pkg upgrade
pkg install -y nodejs-lts git unzip

# If "pkg update" warns "No mirror or mirror group selected", run once:
# termux-change-repo
