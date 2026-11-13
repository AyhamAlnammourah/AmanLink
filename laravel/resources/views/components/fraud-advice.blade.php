@props(['advice'])
<section class="result-section" data-fraud-advice lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale()==='ar'?'rtl':'ltr' }}">
    @if($advice['show_banner'])<aside class="privacy-notice" data-never-ask><h2>{{ __('fraud.banner_title') }}</h2><p>{{ __('fraud.banner') }}</p></aside>@endif
    <div data-advice-spoken><h2>{{ __('fraud.now') }}</h2><ol>@foreach($advice['steps'] as $step)<li>{{ $step }}</li>@endforeach</ol></div>
    <details @if($advice['money_lost']) open @endif data-money-lost><summary>{{ __('fraud.lost_title') }}</summary><ol><li data-bank-first>{{ __('fraud.bank_first') }}</li><li>{{ __('fraud.report_second') }}</li></ol></details>
    @if($advice['banks'])<h3>{{ __('fraud.bank_lookup') }}</h3><p>{{ __('fraud.lookup_limits') }}</p><ul>@foreach($advice['banks'] as $bank)<li>{{ $bank['name'] }} · <bdi>{{ $bank['number'] }}</bdi> · <a href="{{ $bank['source_url'] }}" rel="noreferrer">{{ __('fraud.source') }}</a> · {{ __('fraud.verified') }}: {{ \App\Services\DisplayTime::iso8601($bank['verified_at']) }}</li>@endforeach</ul>@else<p>{{ __('fraud.bank_empty') }}</p>@endif
    <h3>{{ __('fraud.reporting') }}</h3><p>{{ __('fraud.trc_scope') }}</p>
    <p><a href="{{ route('directory.index',['type'=>'bank']) }}">{{ __('fraud.find_bank') }}</a></p>
    @forelse($advice['reporting'] as $channel)<p>{{ $channel['name'] }} · <bdi>{{ $channel['value'] }}</bdi> · <a href="{{ $channel['source_url'] }}" rel="noreferrer">{{ __('fraud.source') }}</a> · {{ __('fraud.verified') }}: {{ \App\Services\DisplayTime::iso8601($channel['verified_at']) }}</p>@empty<p>{{ __('fraud.reporting_empty') }}</p>@endforelse
    @if(!$advice['psd_available'])<p role="status">{{ __('fraud.psd_unavailable') }}</p>@endif
    <div class="result-actions"><button type="button" class="btn btn--ghost" data-fraud-read data-speech-locale="{{ app()->getLocale() }}" data-speech-unavailable="{{ __('fraud.speech_unavailable') }}" data-speech-error="{{ __('fraud.speech_error') }}" data-speech-ready="{{ __('fraud.speech_ready') }}">{{ __('fraud.read') }}</button><button type="button" class="btn btn--ghost" data-fraud-stop>{{ __('fraud.stop') }}</button></div><p role="status" data-fraud-speech-status></p>
</section>
<script type="module" src="{{ asset('js/fraud-speech.mjs') }}?v={{ filemtime(public_path('js/fraud-speech.mjs')) }}"></script>
