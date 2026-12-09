---
name: "jira-deven-intake"
description: "Turn client chats, notes or voice transcripts into prioritised bugs, features and ideas, dedupe against a chosen Jira space, and log them after approval.Use this skill when the user wants to log client requests into Jira"
---

# Jira client intake

Use this skill when the user wants to log client requests (from WhatsApp or Teams chats, call notes, a description, or a voice note) into Jira. Each customer has their own Jira space (project). The skill picks the space, parses the input into items, checks for duplicates, shows a draft, and writes only after the user approves.

## Rules that always apply
- Never write to Jira before the user approves the draft table.
- Never choose the space for the user. Always ask, even if only one exists.
- Only write to the space the user picked. Never to any other.
- Never delete, transition, or reassign existing issues. Only create items and add comments.
- Do not invent details. If something is unclear, list it as an open question on the item.
- Keep the client's original words verbatim in the item. Write titles and details in English.
- If a tool call fails, retry once with corrected input, then report the error plainly.

## Prerequisites
The Atlassian connector must be enabled. If no Atlassian or Jira tools are available, stop and tell the user to connect Atlassian in this app, then try again. Some Atlassian operations are reached through `discover`, then `executeRead` or `executeWrite`. Use only operation names that `discover` returns. If tools are deferred, load them first with the tool-search tool.

## Step 1: Find the site
Call `getAccessibleAtlassianResources` once and reuse the `cloudId`. If there is more than one site, ask which to use.

## Step 2: List all spaces and ask the user to pick
1. List every project the user can access with `listJiraProjects` (via `discover` and `executeRead`). Page until `isLast` is true.
2. Include all types of space. Do not filter any out. Label each by `projectTypeKey`: `service_desk` is a service project, `software` is a software project, `business` is a work-management project.
3. Show a numbered list: name, key, type. Ask the user to choose one space. Use the interactive question tool if it exists, otherwise ask in text.
4. Remember whether the chosen space is a service project. It decides how items are created in Step 8.

## Step 3: Learn what the space supports
- Service project: call `getJsmRequestCreationOptions` with the project key to get the service desk ID and request types. Call `getJsmRequestTypeFields` for each request type you may use, to learn required fields and whether a priority field exists.
- Software or business project: call `listJiraProjectIssueTypesMetadata` for valid issue types.

Map item types to what exists: Bug to Bug, Feature to Feature request, Story or Task, Idea to Idea or Task, Question to Question or Task. If no reasonable match exists, ask the user which type to use. Do not invent one.

## Step 4: Collect the input
Accept any of: pasted chat, a chat export, a description, call notes, a transcript, or an audio file path.
- Audio: only transcribe if you have a transcription tool available in this session. Otherwise ask the user for a transcript (for example from phone dictation or the WhatsApp transcript). Never claim you transcribed audio you could not. First preference would be your own tools and then CLI if required.
- Mixed Gujarati, Hindi and English: keep original quotes as written, put English in titles and details, and flag any passage you are unsure of.
- If the text clearly names a different client than the chosen space, warn the user and ask before continuing.

## Step 5: Parse into items
Split the input into separate actionable items. Do not merge distinct asks. Do not create items for greetings, thanks, or chatter. Give each item:
- type: bug, feature, idea, or question
- priority: Highest (production down, data loss, security, or blocks the client's business), High, Medium, or Low. Use the names this Jira site uses.
- title: under 80 characters, in English
- details: what, where, steps if given, expected versus actual
- source_quote: the client's own words, verbatim
- possible_change_request: true when it looks like new work beyond what was already agreed. The skill cannot see the contract, so mark it as possible and let the user decide.
- confidence: high, medium, or low, with open questions if low

## Step 6: Dedupe against the chosen space
1. Search the space with `searchJiraIssuesUsingJql`. Use `project = KEY` and open items (`statusCategory != Done`). Also search items resolved in the last 30 days. Page through results.
2. For service projects, `searchJsmRequests` can also be used.
3. Compare by meaning, not keywords. For each item decide: new, duplicate (same issue already open), update (open issue exists but this adds new information), or possible regression (a similar item was recently resolved).
4. For duplicates and updates, record the existing key.

## Step 7: Show the draft and get approval
Show one table: number, action (new, comment on KEY, possible regression of KEY), type, priority, title, flags. Show full details and source quote for each item below the table. Ask the user to approve all, approve some, or edit. Apply edits and show the updated table. Write nothing until the user clearly approves.

## Step 8: Write to Jira
Service project:
- New item: `createJsmRequest` with the service desk ID, request type ID, and `requestFieldValues` from Step 3. Put the details and the client's quote in the description. If priority is not a field on the request type, set it afterwards with `editJiraIssue`.
- Items are created under the connected user's account. A client sees a request in the portal only if they are its reporter, a participant, or share its organization. After writing, tell the user this. Do not claim the client can see the item.
- Scope or billing notes: add as an internal note (`addOrEditJiraIssueComment` with `jsmCommentType: internalNote`).
- Duplicates and updates: add a comment to the existing key. Default to an internal note. Use a public comment only if the user asks.

Software or business project:
- New item: `createJiraIssue` with the issue type, priority, summary, and description. Add the label `client-intake`.
- Duplicates and updates: `addOrEditJiraIssueComment` on the existing key.

## Step 9: Report
Give a short summary: created items with keys and links, comments added, anything skipped or failed, and open questions still needing the client. For service projects, repeat the portal visibility note once. End by asking whether the user wants to process more input for the same space or pick another.