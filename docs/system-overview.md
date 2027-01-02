# The Stanmore Society: how our website and planning watch work

*Overview for the committee, January 2027*

This describes the **target arrangement**. Not everything is in place yet: see *Status* at the end.

The system does two jobs: it **watches planning applications** in HA7 and helps us respond to them, and it **runs a new website** that committee members can contribute to by email. Software does the collecting and drafting; a person decides what is published or sent to Harrow.

```mermaid
flowchart TB
    committee(["Committee members"])
    harrow["Harrow Council<br/>planning portal"]
    officers["Harrow Council<br/>case officers"]
    nexus["PlanNexus"]

    subgraph addresses["ImprovMX"]
        blogmail["blog-posts@"]
        planmail["planning@"]
    end

    gmail["Gmail inbox"]

    subgraph github["GitHub"]
        actions["Actions<br/>(automation, with Copilot AI)"]

        planning["Planning data<br/>(private)"]
        proposed["Proposed changes"]
        content["Website content<br/>(public)"]

        pages["Pages<br/>(website hosting)"]
    end

    planner(["Planning approver<br/>email"])
    editor(["Website approver<br/>browser"])
    public(["Public"])

    harrow -->|"1. Public records"| nexus
    nexus -->|"2. Daily check and documents"| actions
    harrow -->|"3. Notification email"| planmail
    planmail -->|"4. Delivered"| gmail
    gmail -->|"5. Collected"| actions
    actions -->|"6. Assessments and letters"| planning
    planning -->|"7. Emails"| planner
    planner -->|"8. Replies"| planning
    planner -->|"9. Comment letter"| officers
    committee -->|"10. Drafts and photos"| blogmail
    blogmail -->|"11. Delivered"| gmail
    actions -->|"12. Proposes"| proposed
    editor -->|"13. Reviews and approves"| proposed
    proposed -->|"14. Accepted"| content
    planning -->|"16. Open applications table"| pages
    content -->|"15. Publishes"| pages
    pages -->|"17. Read"| public
```

## Who and what is involved

**Harrow planning portal.** The council's official public record of planning applications, documents and decisions. Harrow also emails us about some applications. We do not control it.

**Harrow case officers.** The council staff who handle each application and receive our comments.

**Society email addresses (ImprovMX).** ImprovMX is an email forwarding service. It provides two addresses on our own domain: **planning@stanmoresociety.org.uk** for Harrow's notifications, and **blog-posts@stanmoresociety.org.uk** for members' drafts. It passes mail for both to the Gmail inbox, so senders only need to know a Society address.

**PlanNexus.** An outside service that gathers council planning data and offers it in a form software can read. We use it to find applications and download their documents. Our public planning page credits it: "Harrow data sourced via PlanNexus.io".

**Gmail inbox.** A dedicated mailbox that receives everything sent to those two addresses. A small Google script checks it every 15 minutes and wakes the automation when mail is waiting.

**GitHub.** The online service that stores and runs everything else:

- **Repos** (repositories) hold files and their full history. We have two: website content and planning data.
- **Actions** runs our programs on a timetable or when something arrives. Where drafting or assessment is needed, it uses **Copilot**, GitHub's AI service, which is charged by use. Before acting on any incoming email, it checks the sender against an approved list (a whitelist) and checks that the address is genuine. Harrow's planning notices are accepted from any harrow.gov.uk address.
- **Pages** serves the new website to the public. The site draws on both repositories.

**Website content (public).** The website's pages, news posts, photographs and documents.

**Planning data (private).** A record of each application, with its assessment, our response and any letter. Each assessed application has an **Issue**, a discussion thread that we can take part in entirely by email. It is private because it holds our assessments and draft letters.

**Proposed changes.** Changes to the website that are waiting for approval. GitHub calls each one a *pull request*.

**Planning approver (email client).** Reads assessments, chooses our response and sends letters to Harrow. *Currently this is Peter Ward.*

**Website approver (browser).** Decides what goes on the website. *Currently this is also Peter Ward.* Neither role needs any special software.

**Committee members and the public.** Members can contribute news by email. The public read the website.

## The flows

The numbers match the diagram.

### Planning

**1. Public records.** PlanNexus collects Harrow's planning records. There can be a delay before an application appears.

**2. Daily check.** Early each morning, Actions asks PlanNexus what is new or changed in HA7 and records it. This step uses no AI. Documents are downloaded when an application is to be assessed.

**3. Notification.** Harrow emails planning@ about an application.

**4. Delivery.** The email goes straight on to the Gmail inbox. Nobody has to forward it.

**5. Collection.** Actions reads the mail and passes Harrow's notice to the planning system, which notes the comment date and case officer and, if comments are still open, starts an assessment.

**6. Assessment.** Copilot reviews the application's documents against planning policy and files an assessment as an Issue.

**7. Email to the planning approver.** GitHub emails the assessment, and later any answer or draft letter.

**8. Reply.** The planning approver answers by email: *object*, *support*, *neutral*, *skip*, *full review* or a question. For *object*, *support* or *neutral*, a letter is drafted and sent back.

**9. Comment.** The planning approver checks the letter and sends it to the case officer from their own email, then replies *submitted* to record it. **Nothing is sent to Harrow automatically.**

Every Monday an Issue also lists open applications Harrow has *not* emailed about, so any can be picked up. On the 1st of each month another summarises the previous month's applications and responses, ready for committee minutes.

### Website and blog

**10. Contributions.** A listed committee member emails a rough draft, photo or poster to blog-posts@.

**11. Delivery.** The email goes on to the Gmail inbox. It is collected as in flow 5, and Copilot turns it into a short post.

**12. Proposals.** The post is put forward as a proposed change, which is not yet on the website.

**13. Approval.** The website approver reviews each proposal in a browser, then accepts or discards it. Other website changes can be made here too.

**14. Acceptance.** An accepted proposal becomes part of the website content.

**15. Publishing.** Actions then rebuilds the website and releases it through Pages.

**16. Open applications table.** Each day the basic details of applications open for comment are taken from the planning data for the website's planning page. Changes are proposed and approved like any other (flows 13 and 14). Assessments and letters are never copied.

**17. Reading.** The public visit the website, where the planning table links each application back to Harrow's portal.

## Points the committee may ask about

- **Control.** AI drafts; a person approves every publication and every letter. Incoming email is acted on only if it comes from an approved sender (or, for planning notices, Harrow) and the address is verified; anything else is set aside.
- **Privacy.** Assessments and draft letters are private. Anything emailed as a blog draft can be seen publicly *before* approval, so nothing confidential should be sent.
- **Cost.** AI use is metered: roughly US$0.30 to $0.90 for a full assessment and about US$1.10 for a letter. PlanNexus access is a separate subscription.
- **Dependency.** The two approver roles can be held by different people, but one person currently holds both.
- **Status.** The planning watch and blog-by-email are running. Still to do: a DNS change to switch on planning@ and blog-posts@, which are set up in ImprovMX (until then, emails go to the Gmail inbox directly or are forwarded by hand), and have the new website, now at <https://stanmoresociety.github.io/stanmoresociety/>, replace www.stanmoresociety.org.uk.
