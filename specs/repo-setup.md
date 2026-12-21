## Problem Statement

The repository is empty apart from agent documentation. I want to build a full-stack flash card progressive web app with a Typescript/ React front end and a Python/FastAPI back end, and deploy it on Railway. Without an agreed repository organization, toolchain and deployment topology, each feature would reinvent those choices, deploys would be fragile, and the app could not be shipped reliably. I need a deployable foundation first: a monorepo where both halves build, are checked in CI, and run on Railway behind a single origin, before any product feature is built.

## Solution
