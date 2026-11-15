<?php

use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;

/*
|--------------------------------------------------------------------------
| Create The Application
|--------------------------------------------------------------------------
*/
return Application::configure(basePath: dirname(__DIR__))
    ->withProviders([\App\Providers\GoogleAuthServiceProvider::class, \App\Providers\SafetyServiceProvider::class])
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        api: __DIR__.'/../routes/api.php',
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware) {
        $middleware->prepend(\App\Http\Middleware\RequestCorrelation::class);
        $middleware->prepend(\App\Http\Middleware\SecurityHeaders::class);
        $middleware->prependToPriorityList(\Illuminate\Contracts\Auth\Middleware\AuthenticatesRequests::class,\App\Http\Middleware\MobileApi::class);
        $middleware->web(append: [\App\Http\Middleware\PreventSensitiveCaching::class, \App\Http\Middleware\ApplyWebLanguage::class, \App\Http\Middleware\ApplyPublicContent::class]);
        // cloudflared connects locally and forwards the original HTTPS scheme.
        $middleware->trustProxies(at: ['127.0.0.1', '::1']);
        $middleware->redirectGuestsTo('/');
        $middleware->redirectUsersTo('/scan');
        $middleware->alias([
            'auth' => \Illuminate\Auth\Middleware\Authenticate::class,
            'guest' => \Illuminate\Auth\Middleware\RedirectIfAuthenticated::class,
            'admin' => \App\Http\Middleware\RequireAdmin::class,
            'scan.quota' => \App\Http\Middleware\ScanQuota::class,
            'data.reauth' => \App\Http\Middleware\RequireDataReauthentication::class,
            'mobile.api'=>\App\Http\Middleware\MobileApi::class,
            'mobile.token'=>\App\Http\Middleware\MobileToken::class,
            'smart.quota'=>\App\Http\Middleware\UniversalQuota::class,
        ]);
    })
    ->withExceptions(function (Exceptions $exceptions) {
        $exceptions->shouldRenderJsonWhen(fn($request,$error)=>$request->is('api/v1','api/v1/*')||$request->expectsJson());
        $exceptions->report(function (\Throwable $error) {
            app(\App\Services\SecurityAudit::class)->record('application.failure', 'warning', ['exception_class' => get_class($error)]);
            return false; // Never let default reports serialize SQL bindings, request data or exception text.
        });
        $exceptions->respond(function ($response, $error, $request) {
            if($request->is('api/v1','api/v1/*'))return \App\Services\Mobile\ApiResponse::exception($error,$request,$response);
            $status = $response->getStatusCode();
            if($request->expectsJson()){
                if($error instanceof \Illuminate\Validation\ValidationException)return \App\Http\Middleware\SecurityHeaders::apply($request,$response);
                $safe= response()->json(['message'=>__('security.error_body')],$status);
                if($response->headers->has('Retry-After'))$safe->headers->set('Retry-After',$response->headers->get('Retry-After'));
                return \App\Http\Middleware\SecurityHeaders::apply($request,$safe);
            }
            if (!in_array($status, [400,401,403,404,413,419,422,429,500,502,503])) return \App\Http\Middleware\SecurityHeaders::apply($request,$response);
            $reference = strtolower(\Illuminate\Support\Str::random(12));
            app(\App\Services\SecurityAudit::class)->record('request.error_reference', 'notice', ['http_status' => $status, 'exception_class' => get_class($error)]);
            $retryAfter = max(1, (int) ($response->headers->get('Retry-After') ?? 45));
            return \App\Http\Middleware\SecurityHeaders::apply($request,response()->view('errors.friendly', compact('status', 'reference', 'retryAfter'), $status,
                ['Cache-Control' => 'no-store, private'] + ($status === 429 ? ['Retry-After' => $retryAfter] : [])));
        });
        $exceptions->dontFlash(['auto_receipt','input','id_token','push_token','feedback_payload','secret', 'qr_evidence', 'case_payload', 'message', 'text', 'payload', 'phone', 'target', 'description', 'reason', 'url', 'email',
            'source_url','value','note_ar','note_en','name_ar','name_en','number','purpose','domain','q','sector','asks','pressure','money_lost','bank_id']);
    })->create();
