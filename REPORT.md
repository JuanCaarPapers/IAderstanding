# IAderstanding: Executive PA Functional Report

## Overview

Executive assistant application aggregating Google Workspace (Gmail, Calendar, Drive) to generate intelligent briefs, digests, and reports for busy professionals.

**Stack**: FastAPI + Next.js 14 + PostgreSQL 16 + Claude API (Sonnet 4.6 synthesis, Haiku 4.5 routing)  
**Auth**: OAuth 2.0 with Google Workspace  
**Deployment**: Docker Compose with hot reload  
**Migrations**: Alembic for versioning  
**Roadmap**: Notion integration with MCP sync

---

## Functional Analysis

### Core Capabilities

1. **Data Aggregation**
   - Pull unread emails from Gmail (last 24h, filtered by priority)
   - Fetch calendar events (upcoming 7 days, extract attendees + context)
   - List Drive files (recent + shared, extract summaries)

2. **Intelligent Synthesis**
   - Route queries to Claude Sonnet 4.6 for analysis/summary
   - Route classification to Claude Haiku 4.5 for tagging
   - Generate briefings (executive summary of key items)
   - Generate digests (categorical summaries: meetings, email, actions)
   - Generate reports (formatted, exportable output)

3. **User Interaction**
   - Web dashboard (Next.js) showing digest view
   - Query interface for custom analysis
   - Export to PDF/Email capability
   - Historical tracking of generated briefs

4. **Security Constraints**
   - OAuth tokens never logged or sent to LLM
   - Email bodies never persisted in database
   - System prompts are static strings (no dynamic injection)
   - Temperature ≤0.7 for all LLM calls (consistency over creativity)

---

## User Stories

### Story 1: Executive Morning Briefing
**As** a busy executive  
**I want** a morning briefing of critical emails, calendar changes, and action items  
**So that** I can stay informed without reading 100+ emails

**Acceptance Criteria:**
- [ ] Dashboard loads within 3 seconds
- [ ] Briefing includes: top 5 urgent emails, today's calendar summary, pending actions
- [ ] Results sorted by priority/urgency
- [ ] Can export briefing as PDF email-ready format

### Story 2: Meeting Preparation
**As** a meeting attendee  
**I want** instant context about upcoming meetings (attendees, related emails, shared docs)  
**So that** I can prepare efficiently without manual searching

**Acceptance Criteria:**
- [ ] Click calendar event → see related emails + Drive files
- [ ] Auto-extracted attendee profiles (if available)
- [ ] One-click "prepare briefing" generates summary
- [ ] Results include relevant email chains linked to attendees

### Story 3: Weekly Digest
**As** a manager  
**I want** automated weekly digest (meetings held, decisions made, blockers identified)  
**So that** I can delegate with context and track team progress

**Acceptance Criteria:**
- [ ] Digest groups by project/team/category
- [ ] Includes meeting summaries (attendees, decisions, TODOs)
- [ ] Flags blockers/escalations for quick triage
- [ ] Exportable as weekly report to stakeholders

### Story 4: Smart Search with Context
**As** a user  
**I want** natural language search across email/calendar/docs  
**So that** I find information faster than Gmail's native search

**Acceptance Criteria:**
- [ ] "What did we discuss about Project X last week?" → surfaces relevant emails + meeting notes
- [ ] Search understands pronouns/references ("that deal", "the Q2 roadmap")
- [ ] Results ranked by recency + relevance
- [ ] Can drill into email threads from search result

### Story 5: Action Item Tracking
**As** a professional  
**I want** system to extract and track action items from email/meetings  
**So that** nothing falls through the cracks

**Acceptance Criteria:**
- [ ] System auto-extracts "due date + owner + description" from email/calendar notes
- [ ] Dashboard shows all pending actions (by owner, due date)
- [ ] Can mark complete from dashboard
- [ ] Weekly reminder of overdue items

---

## Gherkin Scenarios

### Feature: Email Briefing Generation
```gherkin
Feature: Generate daily email briefing
  As an executive
  I want automatic daily briefing of critical emails
  So I can prioritize without reading all 100+ messages

  Background:
    Given user is authenticated with Google OAuth
    And Gmail has 150 unread emails from last 24 hours
    And 5 emails are marked as high-priority (starred/from VIPs)

  Scenario: Generate morning briefing with default settings
    When user clicks "Generate Briefing" on dashboard
    Then system fetches unread emails from last 24 hours
    And system ranks emails by priority (starred, from boss, from clients)
    And system returns top 5 emails with 2-sentence summaries
    And response time is under 3 seconds
    And briefing is displayed in dashboard sorted by urgency

  Scenario: Briefing excludes auto-categorized emails
    Given Gmail has marketing + newsletter emails (auto-labeled)
    When user clicks "Generate Briefing"
    Then system excludes auto-categorized labels by default
    And user can customize exclusion rules in settings
    And briefing shows only manually-labeled or direct emails

  Scenario: Error handling - Gmail API unavailable
    Given Google API is temporarily unavailable
    When user requests briefing
    Then system returns cached briefing from last 6 hours if available
    Or shows clear error: "Gmail temporarily unavailable, retry in 5 minutes"
    And error is logged without exposing OAuth token
```

### Feature: Calendar Context Aggregation
```gherkin
Feature: Aggregate meeting context from calendar + email + docs
  As a meeting attendee
  I want context for upcoming meetings without manual searching
  So I can prepare efficiently

  Background:
    Given user has Google Calendar with 3 meetings this week
    And calendar event includes attendee list + description
    And related emails exist in Gmail threads with attendees

  Scenario: View meeting context one-click
    When user clicks upcoming calendar event
    Then system displays:
      - Event title, time, attendees, location
      - Related email threads (filtered by attendee addresses)
      - Drive files linked in event description or recent emails
      - AI-generated summary of discussion topics from emails
    And summary is generated within 2 seconds
    And system clearly indicates source (email vs. calendar description)

  Scenario: Meeting preparation briefing
    When user clicks "Prepare for meeting" button
    Then system generates briefing including:
      - Attendee profiles (name, recent interactions)
      - Key decisions from previous meetings with same group
      - Pending action items assigned to attendees
      - Related project status from Drive files
    And briefing is formatted as markdown for export

  Scenario: Handle missing or sparse context
    Given calendar event has minimal description + no recent emails
    When user requests context
    Then system returns:
      - Available: attendee list, event time
      - Message: "No related emails found in last 30 days"
      - Option: manually paste previous discussion thread
```

### Feature: Weekly Digest Report
```gherkin
Feature: Generate weekly digest with decisions and action items
  As a manager
  I want weekly digest of team activity
  So I can track progress and identify blockers

  Background:
    Given calendar shows 12 meetings from this week
    And Gmail has 300 emails (some threads)
    And 40 emails are flagged or starred

  Scenario: Generate standard weekly digest
    When user clicks "Generate Weekly Digest" on Friday
    Then system aggregates:
      - All meetings from Mon-Fri with attendees + summaries
      - Flagged/starred emails categorized by topic
      - Extracted action items (owner + due date)
      - Identified decisions from meeting notes
    And digest is grouped by project/team
    And digest shows blockers/escalations at top
    And digest can be exported as PDF or email-ready HTML

  Scenario: Digest shows decision tracking
    Given meetings contain decisions ("We'll use vendor X for Y")
    When digest is generated
    Then system extracts decisions and shows:
      - Decision statement + date
      - Who made it + context
      - Related follow-up actions
    And decisions are flagged if owner/deadline unclear

  Scenario: Handle multi-project digest
    Given user manages 3 projects with separate email lists
    When weekly digest is generated
    Then system shows:
      - Summary section (top blockers across all projects)
      - Per-project sections (meetings, decisions, actions)
      - Cross-project dependencies or conflicts
```

### Feature: Natural Language Search
```gherkin
Feature: Search email, calendar, and docs with natural language
  As a user
  I want to find information using conversational queries
  So I don't need to remember email addresses or folder names

  Background:
    Given Gmail has email threads about "Q2 budget review"
    And calendar has meeting "Q2 Planning" with 5 attendees
    And Drive has "Q2_Roadmap.docx" shared by finance team

  Scenario: Search by project name with context
    When user searches "What did we discuss about Q2 budget?"
    Then system returns:
      - Related emails sorted by date (most recent first)
      - Relevant calendar meetings with attendees
      - Drive documents mentioned in emails
      - Summary of key points from threads
    And results show which sources matched the query
    And can filter results by date, sender, or category

  Scenario: Search understands pronouns and references
    When user searches "What was decided in that Q2 meeting?"
    Then system:
      - Identifies recent Q2-related meetings
      - Extracts decisions from meeting notes
      - Shows related email follow-ups
      - Ranks by relevance + recency

  Scenario: Search returns empty results
    When user searches for topic with no matches
    Then system returns:
      - Clear message: "No emails or meetings found about X"
      - Suggestions: similar topics or nearby dates
      - Option to expand date range or broaden search
```

---

## Technical Constraints

- **OAuth Scope**: Use minimal Google Workspace scopes (read-only for email/calendar/docs)
- **Data Residency**: Email bodies cached only in memory, never persisted to database
- **Token Handling**: OAuth tokens stored securely, never logged or sent to Claude API
- **LLM Prompts**: System prompts are static constants, temperature ≤0.7 for all calls
- **Rate Limiting**: Respect Google API quotas, implement exponential backoff for retries
- **Compliance**: GDPR-aware email handling, delete user data on account removal

---

## Success Metrics

1. **Performance**: Briefing generation < 3 seconds
2. **Accuracy**: User rate extracted action items as "correct" ≥90%
3. **Adoption**: ≥50% of users generate briefing ≥2x per week
4. **Safety**: Zero incidents of OAuth token exposure in logs/API calls
5. **Reliability**: API uptime ≥99.5%, graceful degradation when Google APIs unavailable
