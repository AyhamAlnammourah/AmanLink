@props(['types'])
<div class="scan-grid__items">
    @foreach($types as $type)
        <a href="{{ route('scan.' . $type['id']) }}" class="scan-card {{ $type['id'] === 'link' ? 'scan-card--featured' : '' }}" data-scan-card data-search="{{ strtolower($type['name'] . ' ' . $type['desc']) }}">
            <div class="scan-card__top"><span class="scan-card__icon"><x-icon :name="$type['icon']" /></span><span class="scan-card__number">0{{ $loop->iteration }}</span></div>
            <h3>{{ $type['name'] }}</h3>
            <p>{{ $type['desc'] }}</p>
            <div class="scan-card__bottom"><span>{{ match($type['id']) { 'breach' => 'External check optional', 'domain' => 'Public registry lookup', default => 'Local analysis first' } }}</span><x-icon name="arrow" /></div>
        </a>
    @endforeach
</div>
