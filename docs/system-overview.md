# The Stanmore Society: how our website and planning watch work

*Overview for the committee, January 2027*

This describes the **target arrangement**. Not everything is in place yet: see *Status* at the end.

The system does two jobs: it **watches planning applications** in HA7 and helps us respond to them, and it **runs a new website** that committee members can contribute to by email. Software does the collecting and drafting; a person decides what is published or sent to Harrow.

```mermaid
flowchart TB
    committee(["Committee members"])
    harrow["Harrow Council<br/>planning portal and case officers"]
    nexus["PlanNexus"]

    subgraph addresses["ImprovMX: Society email addresses"]
        blogmail["blog-posts@"]
        planmail["planning@"]
    end

    gmail["Gmail inbox"]

    subgraph github["GitHub"]
        actions["Actions<br/>(automation, with Copilot AI)"]

        subgraph watch["Planning repo: planning-watch (private)"]
            issues["Issues<br/>(one per application)"]
            records["Application records"]
        end

        subgraph site["Website repo (public)"]
            content["Static content<br/>(pages, news, photos)"]
        end

        pages["Pages<br/>(website hosting)"]
    end

    me(["Approver<br/>email and browser"])
    public(["Public"])

    harrow -->|"1. Public records"| nexus
    nexus -->|"2. Daily check and documents"| actions
    harrow -->|"3. Notification email"| planmail
    planmail -->|"4. Delivered"| gmail
    gmail -->|"5. Collected"| actions
    actions -->|"6. Assessments and letters"| issues
    issues -->|"7. Emails"| me
    me -->|"8. Replies"| issues
    me -->|"9. Comment letter"| harrow
    committee -->|"10. Drafts and photos"| blogmail
    blogmail -->|"11. Delivered"| gmail
    actions -->|"12. Proposed changes"| content
    me -->|"13. Reviews and approves"| content
    content -->|"14. Publishes"| pages
    records -->|"15. Open applications table"| pages
    pages -->|"16. Read"| public
```

## Who and what is involved

**Harrow planning portal.** The council's official public record of planning applications, documents and decisions. Harrow also emails us about some applications, and its case officers receive our comments. We do not control it.

**Society email addresses (ImprovMX).** ImprovMX is an email forwarding service. It provides two addresses on our own domain: **planning@stanmoresociety.org.uk** for Harrow's notifications, and **blog-posts@stanmoresociety.org.uk** for members' drafts. It passes mail for both to the Gmail inbox, so senders only need to know a Society address.

**PlanNexus.** An outside service that gathers council planning data and offers it in a form software can read. We use it to find applications and download their documents. Our public planning page credits it: "Harrow data sourced via PlanNexus.io".

**Gmail inbox.** A dedicated mailbox that receives everything sent to those two addresses. A small Google script checks it every 15 minutes and wakes the automation when mail is waiting.

**GitHub.** The online service that stores and runs everything else:

- **Repos** (repositories) hold files and their full history. We have two, described below.
- **Actions** runs our programs on a timetable or when something arrives. Where drafting or assessment is needed, it uses **Copilot**, GitHub's AI service, which is charged by use.
- **Pages** serves the new website to the public. The site draws on both repositories.

**Website repository (public).** Mostly fixed, or "static", content: the website's pages, news posts, photographs and documents. Changes are proposed and approved before they are published.

**Planning repository, planning-watch (private).** Mostly **Issues**, which are discussion threads. Each assessed application has its own, keeping the assessment, our response and any letter together, and we can take part entirely by email. It also keeps a record of each application. It is private because it holds our assessments and draft letters.

**Approver (email client and browser).** The human decision-maker: reads assessments, chooses our response, sends letters and approves what goes on the website. No special software is needed. *Currently this is Peter Ward.*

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

**7. Email to the Approver.** GitHub emails the assessment, and later any answer or draft letter.

**8. Reply.** The Approver answers by email: *object*, *support*, *neutral*, *skip*, *full review* or a question. For *object*, *support* or *neutral*, a letter is drafted and sent back.

**9. Comment.** The Approver checks the letter and sends it to the case officer from their own email, then replies *submitted* to record it. **Nothing is sent to Harrow automatically.**

Every Monday an Issue also lists open applications Harrow has *not* emailed about, so any can be picked up. On the 1st of each month another summarises the previous month's applications and responses, ready for committee minutes.

### Website and blog

**10. Contributions.** A listed committee member emails a rough draft, photo or poster to blog-posts@.

**11. Delivery.** The email goes on to the Gmail inbox. It is collected as in flow 5, and Copilot turns it into a short post.

**12. Proposals.** The post is offered to the website repository as a *pull request*: a proposed change that is not yet on the website.

**13. Approval.** The Approver reviews each proposal in a browser, then merges (accepts) or closes (discards) it. Other website changes can be made here too.

**14. Publishing.** Merging makes Actions rebuild the website and release it through Pages.

**15. Open applications table.** Each day the basic details of applications open for comment are taken from planning-watch for the website's planning page. Changes are proposed and approved like any other (flows 12 and 13). Assessments and letters are never copied.

**16. Reading.** The public visit the website, where the planning table links each application back to Harrow's portal.

## Points the committee may ask about

- **Control.** AI drafts; a person approves every publication and every letter.
- **Privacy.** Assessments and draft letters are private. Anything emailed as a blog draft can be seen publicly *before* approval, so nothing confidential should be sent.
- **Cost.** AI use is metered: roughly US$0.30 to $0.90 for a full assessment and about US$1.10 for a letter. PlanNexus access is a separate subscription.
- **Dependency.** The system currently relies on one person to approve and send.
- **Status.** The planning watch and blog-by-email are running. Still to do: set up planning@ and blog-posts@ in ImprovMX (until then, emails go to the Gmail inbox directly or are forwarded by hand), and have the new website, now at <https://stanmoresociety.github.io/stanmoresociety/>, replace www.stanmoresociety.org.uk.
