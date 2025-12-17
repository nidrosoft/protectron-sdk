# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2025-12-17

### Added

- Initial release of Protectron SDK
- Core `ProtectronAgent` client for audit logging
- Event types for EU AI Act compliance (Article 12)
- Human-in-the-Loop (HITL) approval workflows (Article 14)
- Emergency stop detection (Article 14)
- Automatic PII redaction for privacy protection
- Thread-safe event buffering with disk persistence
- Trace context for distributed tracing
- Session management
- Logging methods:
  - `log_action()` - Log agent actions
  - `log_decision()` - Log decisions with reasoning
  - `log_tool_call()` - Log tool/API calls
  - `log_llm_call()` - Log LLM API calls
  - `log_error()` - Log errors
  - `log_delegation()` - Log multi-agent delegation
  - `log_human_override()` - Log human overrides
- Configuration via constructor or environment variables
- Comprehensive test suite
- Examples for basic usage, HITL, and custom agents

### Framework Integrations (Coming Soon)

- LangChain callback handler
- CrewAI integration
- AutoGen integration
- OpenAI Assistants integration
