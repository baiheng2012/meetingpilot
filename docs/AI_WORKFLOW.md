# How I use AI to build MeetingPilot

## Toolkit (in this repo)
| Piece | File | Problem it solves |
|---|---|---|
| Project memory | CLAUDE.md | Conventions and commands are known at session start |
| Guard hook | .claude/hooks/protect_files.py | Blocks hand-editing generated files and secrets |
| Feedback hook | .claude/hooks/post_edit_check.py | Relay/TypeScript errors are fed back right after each edit |
| Slash commands | .claude/commands/ | One command for the model -> schema -> frontend workflow |
| Subagents | .claude/agents/ | Read-only schema reviewer; test writer |
| MCP server | tools/mcp_server/ | Read-only access to meeting data via GraphQL |

## Status
Built and committed. Not yet exercised end to end in Claude Code (TODO).


