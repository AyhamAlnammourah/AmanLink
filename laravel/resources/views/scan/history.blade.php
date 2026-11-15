@extends('layouts.app')
@section('title', __('Scan History'))
@section('content')
<div class="interface-page">
  <header class="interface-heading">
    <h1>{{ __('Scan History') }}</h1>
    <p>
      {{ __('Your past scan results. Only metadata is stored — no raw input data.') }}
    </p>
  </header>

  @if($scans->isEmpty())
    <div>

      <h2>{{ __('No scans yet') }}</h2>
      <p>{{ __('Start your first scan to see results here.') }}</p>
      <a href="{{ route('scan.index') }}">

        <span>{{ __('Start Scanning') }}</span>
      </a>
    </div>
  @else
    <div>
      @foreach($scans as $scan)
        @php
          $isThreat = $scan->threat_level === 'potential_threat';
          $isCaution = $scan->threat_level === 'use_caution';
          $isSafe = $scan->threat_level === 'no_warning';
        @endphp
        <article>
          <div class="history-row">
            <span class="state-mark state-mark--{{ $isThreat ? 'potential_threat' : ($isCaution ? 'use_caution' : ($isSafe ? 'no_warning' : 'inconclusive')) }}" aria-hidden="true">{{ $isThreat ? '!' : ($isCaution ? '•' : ($isSafe ? '✓' : '?')) }}</span>

            <div>
              <div>
                <span>
                  {{ $scan->scan_type_label }}
                </span>
                <span class="ltr-data" dir="ltr" lang="en">
                  · {{ $scan->created_at->timezone('Asia/Amman')->format('Y-m-d H:i') }} (Asia/Amman)
                </span>
              </div>

              <h3>
                {{ $scan->summary }}
              </h3>

              <div>
                <span>
                  {{ $scan->threat_label }}
                </span>
              </div>
            </div>
          </div>

          <div>
            <a href="{{ route('scan.index') }}">

              <span>{{ app()->getLocale() === 'ar' ? 'إعادة الفحص' : 'Re-verify' }}</span>
            </a>
          </div>
        </article>
      @endforeach
    </div>

    <div>
      {{ $scans->links('pagination.links') }}
    </div>
  @endif

  <div>
    <div>

      <span>{{ app()->getLocale() === 'ar' ? 'تذكير بالخصوصية: لا يتم تخزين نصوص الرسائل أو الملفات إطلاقاً في السجل.' : 'Strict zero retention: raw message text and file attachments are never saved.' }}</span>
    </div>
    <a href="{{ route('legal.page', ['page' => 'privacy']) }}">
      <span>{{ app()->getLocale() === 'ar' ? 'ميثاق الخصوصية' : 'Privacy Charter' }}</span>

    </a>
  </div>
</div>
@endsection
