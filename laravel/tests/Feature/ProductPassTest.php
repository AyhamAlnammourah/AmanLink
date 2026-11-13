<?php
namespace Tests\Feature;
use Tests\TestCase;
final class ProductPassTest extends TestCase {
 public function test_upload_configuration_is_inherited_by_server_children():void {
  $ini=file_get_contents(base_path('../docker/php/conf.d/99-amanlink.ini'));
  $this->assertStringContainsString('upload_max_filesize=16M',$ini);
  $this->assertStringContainsString('post_max_size=18M',$ini);
  $launcher=file_get_contents(base_path('../start.ps1'));
  $this->assertStringContainsString('PHP_INI_SCAN_DIR',$launcher);
  $this->assertStringContainsString('SkipAccountCleanup',$launcher);
 }
 public function test_engine_diagnostics_distinguish_missing_refused_and_connected_without_credentials():void {
  config(['services.engine_secret'=>'']);$this->assertSame('not_configured',app(\App\Services\EngineDiagnostics::class)->inspect()['state']);
  config(['services.engine_secret'=>'synthetic-test-credential']);
  $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate',['--force'=>true]);
  \Illuminate\Support\Facades\Http::fake(['*'=>\Illuminate\Support\Facades\Http::response([],403)]);
  $this->assertSame('refused',app(\App\Services\EngineDiagnostics::class)->inspect()['state']);
  \Illuminate\Support\Facades\Http::swap(new \Illuminate\Http\Client\Factory);\Illuminate\Support\Facades\Http::fake(['*'=>\Illuminate\Support\Facades\Http::response(['providers'=>['gemini_api_key'=>true]])]);
  $d=app(\App\Services\EngineDiagnostics::class)->inspect();$this->assertTrue($d['connected']);$this->assertStringNotContainsString('synthetic-test-credential',json_encode($d));
 }
}


