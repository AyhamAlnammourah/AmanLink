@props(['advice', 'speech' => true])
<details class="result-disclosure" data-fraud-advice @if($advice['money_lost']) open @endif>
    <summary>{{ __('fraud.now') }}</summary>
    <div class="result-disclosure__body">
    @if($advice['show_banner'])<aside data-never-ask><h2>{{ __('fraud.banner_title') }}</h2><p>{{ __('fraud.banner') }}</p></aside>@endif
    <div data-advice-spoken><ol>@foreach($advice['steps'] as $step)<li>{{ $step }}</li>@endforeach</ol></div>
    <details @if($advice['money_lost']) open @endif data-money-lost><summary>{{ __('fraud.lost_title') }}</summary><ol><li data-bank-first>{{ __('fraud.bank_first') }}</li><li>{{ __('fraud.report_second') }}</li></ol></details>
    @if($advice['banks'])<h3>{{ __('fraud.bank_lookup') }}</h3><p>{{ __('fraud.lookup_limits') }}</p><ul>@foreach($advice['banks'] as $bank)<li>{{ $bank['name'] }} · <bdi>{{ $bank['number'] }}</bdi> · <a href="{{ $bank['source_url'] }}" rel="noreferrer">{{ __('fraud.source') }}</a> · {{ __('fraud.verified') }}: {{ \App\Services\DisplayTime::iso8601($bank['verified_at']) }}</li>@endforeach</ul>@else<p>{{ __('fraud.bank_empty') }}</p>@endif
    <h3>{{ __('fraud.reporting') }}</h3><p>{{ __('fraud.trc_scope') }}</p>
    <p><a href="{{ route('directory.index',['type'=>'bank']) }}">{{ __('fraud.find_bank') }}</a></p>
    @forelse($advice['reporting'] as $channel)<p>{{ $channel['name'] }} · <bdi>{{ $channel['value'] }}</bdi> · <a href="{{ $channel['source_url'] }}" rel="noreferrer">{{ __('fraud.source') }}</a> · {{ __('fraud.verified') }}: {{ \App\Services\DisplayTime::iso8601($channel['verified_at']) }}</p>@empty<p>{{ __('fraud.reporting_empty') }}</p>@endforelse
    @if(!$advice['psd_available'])<p role="status">{{ __('fraud.psd_unavailable') }}</p>@endif
    @if($speech)
        <x-speech-control target="[data-advice-spoken]" data-fraud-read />
    @endif
    </div>
</details>
