@extends('layouts.app')
{{-- TODO-LEGAL-REVIEW: human verification and substantive rights fulfillment are required. --}}
@section('title',__('legal.inbox'))
@section('content')
<div class="interface-page">
<section><h1>{{ __('legal.inbox') }}</h1><p>{{ __('legal.admin_confirm') }}</p>
@forelse($tickets as $ticket)
 <article><h2>#{{ $ticket->id }} · {{ __('legal.kinds.'.$ticket->kind) }}</h2>
 <p>{{ $ticket->user?->email ?? __('legal.anonymous') }} · {{ __('legal.categories.'.$ticket->category) }}</p>
 <p>{{ __('legal.created') }}: {{ $ticket->created_at->timezone('Asia/Amman')->format('Y-m-d H:i') }} · {{ __('legal.due') }}: {{ $ticket->due_at->timezone('Asia/Amman')->format('Y-m-d H:i') }}</p>
 <form method="POST" action="{{ route('legal.update',$ticket) }}">@csrf @method('PUT')<input type="hidden" name="lang" value="{{ app()->getLocale() }}">
  <label for="status-{{ $ticket->id }}">{{ __('legal.status') }}</label><select id="status-{{ $ticket->id }}" name="status">@foreach(['pending','in_progress','completed'] as $status)<option value="{{ $status }}" @selected($ticket->status===$status)>{{ __('legal.statuses.'.$status) }}</option>@endforeach</select>
  <label><input type="checkbox" name="confirm" value="1" required><span>{{ __('legal.admin_confirm') }}</span></label><button type="submit">{{ __('legal.save') }}</button>
 </form></article>
@empty<p>{{ __('legal.empty') }}</p>@endforelse
{{ $tickets->links('pagination.links') }}</section>
</div>
@endsection
