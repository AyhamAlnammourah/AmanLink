<?php
return [
    'unreadable' => 'The scanning engine returned an unreadable result. Please restart both services and try again.',
    'offline' => 'The scanning engine is offline or took too long to respond. Start both AmanLink services, then retry your scan.',
    'unavailable' => 'The scan could not be completed or saved. Please try again; if it continues, check the application logs.',
    'rejected' => 'The scanning engine rejected the connection. Its shared secret must match the web application.',
    'too_large' => 'This upload is too large for the scanning engine.',
    'invalid_input' => 'The scanning engine could not read this input. Please check the file or text and try again.',
    'engine_failed' => 'The scanning engine could not finish this check. Please try again.',
    'evidence_expired' => 'Screenshot evidence expired or changed. Extract the screenshot again, or paste its text without QR evidence.',
    'message_required' => 'Paste a message or extract a screenshot with readable text or a QR link.',
    'not_configured' => 'Scanning is not configured yet. The administrator needs to connect the analysis service.',
    'timeout' => 'The analysis service took too long. Please retry shortly.',
    'too_large' => 'This file is too large. Maximum: 16 MB per file; images: 5 MB.',
];
