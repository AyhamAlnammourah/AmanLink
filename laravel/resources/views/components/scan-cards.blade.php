@props(['types'])
<div class="scan-grid__items">
    @foreach($types as $type)
        <a href="{{ route('scan.' . $type['id']) }}" class="scan-card {{ $type['id'] === 'link' ? 'scan-card--featured' : '' }}" data-scan-card data-search="{{ strtolower($type['name'] . ' ' . $type['desc']) }}">
            <div class="scan-card__top"><span class="scan-card__icon"><x-icon :name="$type['icon']" /></span><span class="scan-card__number">0{{ $loop->iteration }}</span></div>
            <h3>{{ __('catalog.'.$type['id'].'.name') }}</h3>
            <p>{{ __('catalog.'.$type['id'].'.description') }}</p>
            <div class="scan-card__bottom"><span>{{ __($type['id']==='domain'?'product.lookup':($type['id']==='breach'?'product.optional':'product.local')) }}</span><x-icon name="arrow" /></div>
        </a>
    @endforeach
</div>
