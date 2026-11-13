<?php
namespace App\Http\Middleware;
use Closure;
use Illuminate\Http\Request;
final class ApplyWebLanguage
{
    public function handle(Request $request, Closure $next)
    {
        $locale = $request->session()->get('web_locale');
        if (in_array($locale, ['ar', 'en'], true)) app()->setLocale($locale);
        return $next($request);
    }
}
