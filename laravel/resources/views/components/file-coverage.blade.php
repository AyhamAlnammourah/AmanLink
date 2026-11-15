@props(['coverage'])
<section class="result-facts" data-file-coverage>
    <h2>{{ __('file.coverage_title') }}</h2>
    <dl class="result-facts__grid">
        <div>
            <dt>{{ __('file.local_title') }}</dt>
            <dd>{{ $coverage['local'] }}</dd>
            @foreach($coverage['notes'] as $note)
                <dd>{{ $note }}</dd>
            @endforeach
        </div>
        <div>
            <dt>{{ __('file.reputation') }}</dt>
            <dd>{{ $coverage['reputation'] }}</dd>
            @if($coverage['reason'])<dd>{{ $coverage['reason'] }}</dd>@endif
            @if($coverage['retry'])<dd>{{ $coverage['retry'] }}</dd>@endif
        </div>
    </dl>
</section>
