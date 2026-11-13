<?php
// TODO-LEGAL-REVIEW: operational rights and consent wording needs legal approval.
return [
 'title'=>'My data and privacy rights','intro'=>'Download your profile, history metadata and case metadata, together with your consent receipts and privacy requests.',
 'scope'=>'The download excludes raw scan inputs, free-text case titles, evidence snapshots, secrets, sessions and provider keys. Dates use Asia/Amman. Keep the copy on a private device.',
 'reauth'=>'Verify again with the same Google account','reauth_required'=>'Verify again with the same Google account before downloading your data. Authorization lasts five minutes.',
 'reauth_note'=>'Google will ask you to choose an account again. It may reuse an open Google session; a password or MFA prompt is not guaranteed.',
 'reauth_success'=>'Same account verified. Downloads are available for five minutes.','reauth_failed'=>'Verification failed, expired or used a different account. Start a new attempt; downloads remain protected.',
 'download_json'=>'Download my data — JSON','download_csv'=>'Download my data — CSV','invalid_format'=>'Choose JSON or CSV.',
 'csv_headers'=>['Section','Record ID','Field','Value'],
 'requests'=>'Submit and track a privacy request','inbox'=>'Administrator privacy-request inbox','consents'=>'Downloads include receipts recorded since this feature was enabled; no past consent history is invented. Provider permission is specific to the submitted check and does not prove provider use.',
 'delete'=>'Delete my account','delete_note'=>'Confirmation deactivates your account immediately. Sign in with the same Google account within 14 days to restore it. After that window, permanent deletion occurs when the enabled cleanup job runs.',
 'purge_on'=>'Automatic cleanup is enabled and requires the scheduler to run.','purge_off'=>'Automatic cleanup is not enabled; an administrator must enable it for permanent deletion.',
 'phrase'=>'Type DELETE to confirm','confirm'=>'I confirm deactivation and scheduled deletion after the 14-day restore window.','delete_button'=>'Confirm deletion request','delete_invalid'=>'Confirm the request and type DELETE exactly.',
 'delete_success'=>'Account deactivated. Sign in with the same account within 14 days to cancel deletion and restore it. Afterward, the enabled scheduler permanently removes it when running.',
 'admin_blocked'=>'Assign another administrator before deleting the current administrator account.',
];
