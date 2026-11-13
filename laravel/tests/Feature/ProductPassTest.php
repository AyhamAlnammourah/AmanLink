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
}
