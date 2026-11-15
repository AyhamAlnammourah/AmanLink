@extends('layouts.app')
@section('title', __('message.title'))
@section('content')
<div class="interface-page">
<x-experience-result :result="$result" :presentation="$presentation" :fragments="$fragments" :case-payload="$casePayload ?? null" />
@if(isset($feedbackPayload))<x-scan-feedback :payload="$feedbackPayload" :raw-allowed="true" />@endif
</div>
@endsection
