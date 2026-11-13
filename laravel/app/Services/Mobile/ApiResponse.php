<?php
namespace App\Services\Mobile;
use Illuminate\Http\Request;
use Illuminate\Support\Str;
use App\Http\Middleware\SecurityHeaders;
use Illuminate\Validation\ValidationException;

final class ApiResponse {
    public static function text(string $key):array {return ['ar'=>__($key,[],'ar'),'en'=>__($key,[],'en')];}
    public static function meta():array {return ['api_version'=>'v1'];}
    public static function data(mixed $data,int $status=200){return response()->json(['data'=>$data,'meta'=>self::meta()],$status)->header('Cache-Control','no-store, private');}
    public static function error(string $code,int $status,array $fields=[]){
        $error=['code'=>$code,'message'=>self::text('api.'.$code)];
        if($fields)foreach($fields as $field)$error['fields'][$field]=self::text('api.field');
        return response()->json(['error'=>$error,'meta'=>self::meta()+['request_id'=>(string)Str::uuid()]],$status)->header('Cache-Control','no-store, private');
    }
    public static function exception(\Throwable $error,Request $request,$response){
        $status=$error instanceof ApiProblem?$error->status:$response->getStatusCode();
        $code=$error instanceof ApiProblem?$error->errorCode:match($status){401=>'unauthenticated',403=>'forbidden',404=>'not_found',405=>'method_not_allowed',413=>'too_large',415=>'unsupported_media',422=>'validation_failed',429=>'rate_limited',502,503,504=>'unavailable',default=>'internal_error'};
        $safe=self::error($code,$status,$error instanceof ValidationException?array_keys($error->errors()):[]);
        if($response->headers->has('Retry-After'))$safe->header('Retry-After',$response->headers->get('Retry-After'));
        return SecurityHeaders::apply($request,$safe);
    }
}
