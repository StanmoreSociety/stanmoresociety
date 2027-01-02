// Google Apps Script for the blog mailbox's account. It starts the "Blog inbox"
// workflow when mail is waiting, because GitHub's own schedule can be hours late.
// See "Blog by email" in README.md to set it up.

const DISPATCH_URL =
  'https://api.github.com/repos/StanmoreSociety/stanmoresociety/actions/workflows/blog-inbox.yml/dispatches';

/** Run once by hand: authorises the script, starts the timer and tests the token. */
function setUp() {
  ScriptApp.getProjectTriggers()
    .filter((trigger) => trigger.getHandlerFunction() === 'checkMail')
    .forEach((trigger) => ScriptApp.deleteTrigger(trigger));
  ScriptApp.newTrigger('checkMail').timeBased().everyMinutes(15).create();
  startWorkflow();
}

/** The timer runs this. The workflow moves handled mail out of the inbox. */
function checkMail() {
  if (GmailApp.getInboxThreads(0, 1).length) startWorkflow();
}

function startWorkflow() {
  const token = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!token) throw new Error('Add the GITHUB_TOKEN script property');

  const response = UrlFetchApp.fetch(DISPATCH_URL, {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: `Bearer ${token.trim()}`, Accept: 'application/vnd.github+json' },
    payload: JSON.stringify({ ref: 'main' }),
    muteHttpExceptions: true,
  });
  const code = response.getResponseCode();
  if (code < 200 || code >= 300) {
    throw new Error(`GitHub answered ${code}: ${response.getContentText()}`);
  }
  console.log('Started the Blog inbox workflow');
}
