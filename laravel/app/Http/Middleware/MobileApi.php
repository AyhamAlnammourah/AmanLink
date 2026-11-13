<?php
namespace App\Http\Middleware;
use Closure;
use Illuminate\Http\Request;
use App\Services\Mobile\ApiProblem;
final class MobileApi {
    public function handle(Request $r,Closure $next){
        $r->headers->set('Accept','application/json');
        if(!$r->isSecure()&&!app()->environment(['local','testing']))throw new ApiProblem('https_required',403);
        if($r->isMethod('POST')&&$r->query->count())throw new ApiProblem('validation_failed',422);
        $hasBody=$r->getContent()!==''||$r->request->count()>0||$r->files->count()>0;
        if($r->isMethod('POST')&&$hasBody&&!$r->isJson()&&!str_starts_with(strtolower($r->header('Content-Type','')),'multipart/form-data'))throw new ApiProblem('unsupported_media',415);
        app()->setLocale(str_starts_with(strtolower($r->header('Accept-Language','ar')),'en')?'en':'ar');
        $response=$next($r);$response->headers->set('Cache-Control','no-store, private');return $response;
    }
}
