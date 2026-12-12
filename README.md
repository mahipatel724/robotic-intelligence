
# Robotic Intelligence

### Assistive Robotics Research & Analytics Platform

[![Live Demo](https://img.shields.io/badge/Live_Demo-Launch_App-278D83?style=for-the-badge)](https://robotic-intelligence.streamlit.app/)

Robotic Intelligence is an interactive research platform designed to evaluate assistive robotic retrieval workflows, compare accessible control methods, and analyze system reliability through reproducible experiments.

The platform establishes an analytical foundation for future integration with brain-computer interfaces and robotic manipulators.

## Key Features

### Task Control
- Interactive robotic retrieval command interface
- Simulated button and P300-based control methods
- Stage-level execution telemetry
- Configurable failure injection

### Experiment Lab
- Configurable experimental conditions
- Reproducible synthetic data generation
- Adjustable sample sizes and random seeds
- Persistent experiment registry using SQLite

### Performance Analytics
- Experiment-specific performance dashboards
- Retrieval success rates with Wilson confidence intervals
- Execution duration analysis
- Failure stage identification
- Interactive filtering and CSV export

### Statistical Analysis
- Two-proportion z-tests
- Welch's independent-samples t-tests
- Multiple linear regression
- Logistic regression and odds ratios
- Coefficient visualization with confidence intervals
- Interactive fitted prediction explorer

## System Architecture

    User Interface
          |
    Command Abstraction
          |
    Mock Execution Engine
          |
    Telemetry Collection
          |
    SQLite Database
          |
    Statistical Analysis
          |
    Interactive Visualization

## Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| Application | Streamlit |
| Database | SQLite, SQL |
| Data Processing | Pandas, NumPy |
| Statistical Analysis | SciPy, Statsmodels |
| Visualization | Plotly |

## Research Objectives

- Evaluate robotic retrieval reliability across object types.
- Compare accessible control methods.
- Identify execution bottlenecks and failure patterns.
- Establish reproducible experimental evaluation workflows.
- Support future assistive robotics research.

## Local Installation

    git clone <repository-url>
    cd robotic-intelligence
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python -m streamlit run app.py

The application automatically initializes its database
and generates a baseline synthetic experiment.

## Current Limitations

- All execution telemetry is simulated.
- P300 commands are mocked rather than derived from live EEG.
- Statistical findings do not establish real-world robotic performance.
- Predictive models have not undergone external validation.
- Cloud database storage is shared and may not persist across restarts.

## Future Development

- ROS 2 robotic execution integration
- Kinova Gen3 manipulator integration
- EEG-based object selection
- Real-world telemetry collection
- End-to-end assistive task evaluation

## Author

Mahi Patel

UCLA | Cognitive Science, Specialization in Computing
| Data Science & Engineering
