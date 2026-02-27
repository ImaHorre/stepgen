# Inter-Repo Communication Protocol
## StepGen Multi-Repo Coordination System

**Date**: 2026-02-27
**Status**: Active

## Overview

This protocol enables clean coordination between three independent repositories:
- **stepgen** (integration layer)
- **stepgen_ui** (Streamlit dashboard)
- **design_model** (physics engine)

Each repo maintains independence while enabling efficient collaboration through documentation-based communication.

## Communication Channels

### 📤 Integration → Other Repos (Outbound)
```
/stepgen_ui/docs/from_integration_notes.txt     # Instructions for UI team
/design_model/docs/from_integration_notes.txt   # Instructions for physics team
```

### 📥 Other Repos → Integration (Inbound)
```
/stepgen/docs/from_ui_notes.txt                # Updates from UI team
/stepgen/docs/from_design_model_notes.txt      # Updates from physics team
```

## Workflow Examples

### Typical Integration → UI Workflow
1. **Integration team** identifies need for UI changes
2. **Integration team** writes detailed instructions in `/stepgen_ui/docs/from_integration_notes.txt`
3. **UI team** (separate Claude instance) implements changes
4. **UI team** reports status in `/stepgen/docs/from_ui_notes.txt`
5. **Integration team** verifies implementation and provides feedback

### Typical Physics → Integration Workflow
1. **Design model team** adds new features or changes API
2. **Design model team** documents changes in `/stepgen/docs/from_design_model_notes.txt`
3. **Integration team** updates integration layer to use new features
4. **Integration team** tests compatibility and updates documentation

## Claude Instance Instructions

### For Integration Work (stepgen repo)
```bash
# When starting integration work:
"Read docs/from_ui_notes.txt and docs/from_design_model_notes.txt to see latest updates from other teams, then continue with integration work."
```

### For UI Work (stepgen_ui repo)
```bash
# When starting UI work:
"Read docs/from_integration_notes.txt and implement any integration changes needed. When complete, write status to /c/LOCAL/Projects/PE/stepgen/docs/from_ui_notes.txt"
```

### For Physics Work (design_model repo)
```bash
# When starting physics work:
"Check docs/from_integration_notes.txt for integration status. If you make API changes, document them in /c/LOCAL/Projects/PE/stepgen/docs/from_design_model_notes.txt"
```

## File Templates

Each communication file includes:
- **Clear purpose statement**
- **Structured templates** for updates
- **Status tracking sections**
- **Action items** for receiving team

## Benefits

✅ **Async Coordination**: Teams work independently but stay coordinated
✅ **Clear Communication**: Structured updates prevent miscommunication
✅ **Change Tracking**: Full history of requests and implementations
✅ **Repo Independence**: Each team owns their codebase completely
✅ **Scalable**: Works for 2 repos or 20 repos

## Current Status

- **Integration Layer**: Complete and tested ✅
- **UI Integration**: Instructions written, awaiting implementation 🟡
- **Physics Integration**: Stable, no changes needed ✅

## Protocol Rules

1. **Always check communication files** when starting work on any repo
2. **Write detailed updates** when implementing changes from other teams
3. **Include specific details** about what works/doesn't work
4. **Clear status** when communication loop is complete
5. **Keep updates focused** on integration concerns, not internal repo details

This protocol enables efficient multi-repo development while maintaining clean architectural boundaries.