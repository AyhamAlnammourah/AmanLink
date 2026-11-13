@extends('layouts.app')
@section('title', 'Reading & account settings')
@section('content')
<x-experience-preference :user="auth()->user()" id="experience-settings" />
<div class="workspace-header"><div><span class="eyebrow">MAKE ROOM FOR COMFORT</span><h1>Your reading preferences.</h1><p>Settings stay with your account. You can change them at any time.</p></div></div>
<section class="result-section"><form method="POST" action="{{ route('safety.settings.save') }}">@csrf @method('PUT')<div class="form-group"><label for="font-scale">Text size <output data-font-output>{{ auth()->user()->font_scale }}%</output></label><input type="range" id="font-scale" name="font_scale" min="100" max="200" step="10" value="{{ auth()->user()->font_scale }}" data-font-slider></div><label class="consent-label"><input type="checkbox" name="simple_mode" value="1" @checked(auth()->user()->simple_mode)> Use simpler result guidance</label><label class="consent-label"><input type="checkbox" name="auto_read" value="1" @checked(auth()->user()->auto_read)> Read the short result summary aloud automatically when my browser allows it. People nearby may hear it.</label><button class="btn btn--primary">Save preferences</button></form><a href="{{ route('safety.caregiver') }}">Open three-step caregiver setup →</a></section>
<x-account-rights />
@endsection
