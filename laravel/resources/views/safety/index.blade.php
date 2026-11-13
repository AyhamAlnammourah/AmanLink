@extends('layouts.app')
@section('title', 'Safety hub')
@section('content')
<div class="workspace-header"><div><span class="eyebrow">EVERYDAY PROTECTION</span><h1>Small habits. Stronger protection.</h1><p>Tools for sharing safely, supporting family, and practicing the pause before a click.</p></div></div>
<div class="phase-grid">
@foreach(['privacy.image'=>['Image privacy','Inspect hidden image metadata and download a clean copy.'],'safety.phone'=>['Phone reports','Check format and locally reviewed community reports.'],'safety.voice'=>['Speak a message','Dictate, review the transcription, then analyze it.'],'safety.caregiver'=>['Caregiver setup','Three steps to larger text, simpler guidance, and read-aloud.'],'safety.game'=>['Scam practice','Learn with fictional messages and track your progress.'],'reports.create'=>['Report a scam','Submit a private report without an account ID.'],'safety.takedown'=>['Takedown simulator','Prepare a fictional abuse-request draft. Nothing is sent.'],'safety.settings'=>['Reading & account settings','Text size, spoken guidance, data export, and account deletion.']] as $route=>[$title,$description])<a class="result-section safety-card" href="{{ route($route) }}"><h2>{{ $title }}</h2><p>{{ $description }}</p><span>Open →</span></a>@endforeach
</div>
@endsection
