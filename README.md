
# Workflow Factory

Reusable pattern to set up a software factory for building LangGraph workflows. 

One of the core challenges of moving to a software factory pattern for development is determining where and how a human-in-the-loop is required in the development process. This repo includes an opinionated pattern for creating a software factory for building LangGraph workflows, based on the following principles: 
 - Unified pattern for building LangGraph workflows using modular components and clents
 - Clear separation of the surface areas in the codebase that require human review vs do not require human review
 - Surface areas that require human review are narrowly scoped to the minimum amount of information required to maintain codebase
 - Strict conformance tests are applied through CI/CD checks to ensure that code changes adhere to the intended pattern and avoid drift

## LangGraph Workflow Design Pattern

Each LangGraph workflow is built from the following: 
 - Workflows: 
 - Components: 
 - Clients: 

## Human vs AI Scope

[Diagram of human vs AI scope for workflows, components, clients]

## Software Factory Design Pattern




