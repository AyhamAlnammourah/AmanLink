<?php
use Illuminate\Support\Facades\Route;
use App\Http\Controllers\Api\V1\MobileController;

Route::prefix('v1')->middleware('mobile.api')->group(function(){
    Route::get('/openapi.json',function(){
        $path=realpath(base_path('../docs/OPENAPI_V1.json'));
        abort_unless($path && is_file($path),503);
        $document=file_get_contents($path);
        abort_if($document===false,503);
        return response($document,200,['Content-Type'=>'application/json; charset=UTF-8','Cache-Control'=>'no-store, private']);
    })->middleware('throttle:60,1')->name('api.v1.openapi');
    Route::post('/auth/google',[MobileController::class,'login'])->middleware('throttle:mobile-login')->name('api.v1.google');
    Route::middleware(['auth:sanctum','throttle:mobile-token'])->group(function(){
        Route::post('/scan/auto',[\App\Http\Controllers\UniversalScanController::class,'api'])->middleware(['mobile.token:scan','throttle:smart-detect','throttle:scans','smart.quota']);
        Route::get('/me',[MobileController::class,'me'])->middleware('mobile.token:profile');
        Route::get('/history',[MobileController::class,'history'])->middleware('mobile.token:history');
        Route::post('/scan/{scanner}',[MobileController::class,'scan'])->whereIn('scanner',['link','file','sms','qr','domain','email','breach'])->middleware(['mobile.token:scan','throttle:scans','scan.quota']);
        Route::post('/auth/logout',[MobileController::class,'logout'])->middleware('mobile.token:logout');
        Route::get('/tokens',[MobileController::class,'tokens'])->middleware('mobile.token:logout');
        Route::delete('/tokens/{token}',[MobileController::class,'revoke'])->whereNumber('token')->middleware('mobile.token:logout');
        Route::get('/devices',[MobileController::class,'devices'])->middleware('mobile.token:devices');
        Route::post('/devices',[MobileController::class,'register'])->middleware(['mobile.token:devices','throttle:10,1,mobile-devices']);
        Route::delete('/devices/{device}',[MobileController::class,'remove'])->whereNumber('device')->middleware('mobile.token:devices');
        Route::get('/reports',[MobileController::class,'reports'])->middleware('mobile.token:reports');
        Route::post('/reports',[MobileController::class,'report'])->middleware(['mobile.token:reports','throttle:10,1,mobile-reports']);
    });
});
