@extends('layouts.app')
@section('title', 'Your scan workspace')
@section('content')
<x-smart-entry id="workspace-smart" />
<p><a class="btn btn--ghost" href="{{ route('safety.index') }}">Safety hub · أدوات الحماية والعائلة →</a></p>
<div class="workspace-header"><div><span class="eyebrow">YOUR SECURITY WORKSPACE</span><h1>Let’s take a closer look.</h1><p>A link, a message, a file. What would you like to check?</p></div><span class="workspace-badge"><x-icon name="lock" /> Your consent. Your control.</span></div>
<a class="message-entry" href="{{ route('message.index') }}"><x-icon name="message" /><div><h2>Bring the whole message.</h2><p>Extract a screenshot in Arabic or English, review its text, and follow the evidence from the request to the visible destination.</p></div><span class="btn btn--primary">Open message lab <x-icon name="arrow" /></span></a>
<div class="workspace-toolbar"><div><strong>The toolkit</strong><span>7 scan types</span></div><label class="tool-search"><x-icon name="search" /><input type="search" id="tool-search" placeholder="Find a scan type…" aria-label="Find a scan type" aria-controls="scan-tools"></label></div>
<section id="scan-tools" aria-label="Scan types"><x-scan-cards :types="$scanTypes" /><p class="search-empty" role="status" hidden>No matching tools. Try “link”, “file”, or “message”.</p></section>
<div class="workspace-note"><span class="workspace-note__icon"><x-icon name="shield" /></span><div><h2>A useful signal, with the context that matters.</h2><p>Local analysis comes first. Domain lookups use public registries, and optional external checks are clearly marked before you scan.</p></div><a href="{{ route('scan.history') }}">View history <x-icon name="arrow" /></a></div>
@endsection
