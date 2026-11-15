@props(['types'])
<div>
    @foreach($types as $type)
        <a href="{{ route('scan.' . $type['id']) }}" data-scan-card data-search="{{ strtolower($type['name'] . ' ' . $type['desc']) }}">
            <div><span>0{{ $loop->iteration }}</span></div>
            <h3>{{ __('catalog.'.$type['id'].'.name') }}</h3>
            <p>{{ __('catalog.'.$type['id'].'.description') }}</p>
            <div><span>{{ __($type['id']==='domain'?'product.lookup':($type['id']==='breach'?'product.optional':'product.local')) }}</span></div>
        </a>
    @endforeach
</div>
