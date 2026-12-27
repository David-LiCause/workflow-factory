
# Workflow Factory

Reusable pattern to set up a software factory for building LangGraph workflows. 

One of the core challenges of moving to a software factory pattern for development is determining where and how a human-in-the-loop is required in the development process. This repo includes an opinionated pattern for creating a software factory for building LangGraph workflows, based on the following principles: 
 - Unified pattern for building LangGraph workflows using modular components and clents
 - Clear separation of the surface areas in the codebase that require human review vs do not require human review
 - Surface areas that require human review are narrowly scoped to the minimum amount of information required to maintain codebase
 - Strict conformance tests are applied through CI/CD checks to ensure that code changes adhere to the intended project structure and avoid drift

## Workflow Architecture: Overview

Each LangGraph workflow in this repo has the following structure: 
 - Workflows: Lightweight runner that contains the graph logic and manages the state of the workflow. The logic for each node of the graph is defined as re-usable components and clients. 
 - Components: Modular, re-usable components containing the logic for a single node in the workflow, structured as a Python function.  
 - Clients: Modular, re-usable clients that can be used across nodes in the workflow, structured as a Python class. 

## Workflow Architecture: Human vs AI Scope

[Diagram of human vs AI scope for workflows, components, clients]



## Software Factory Development Process

Simple software factory development process that uses Claude Scheduled Tasks, Claude Skills, GitHub Issue templates, and GitHub Actions. 




