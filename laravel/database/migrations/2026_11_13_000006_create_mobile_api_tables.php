<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration {
    public function up(): void {
        Schema::create('personal_access_tokens',function(Blueprint $t){
            $t->id();$t->morphs('tokenable');$t->string('name');$t->string('token',64)->unique();
            $t->text('abilities')->nullable();$t->timestamp('last_used_at')->nullable();$t->timestamp('expires_at')->nullable()->index();$t->timestamps();
        });
        Schema::create('mobile_devices',function(Blueprint $t){
            $t->id();$t->foreignId('user_id')->constrained()->cascadeOnDelete();
            $t->foreignId('personal_access_token_id')->unique()->constrained()->cascadeOnDelete();
            $t->string('platform',10);$t->string('provider',10);$t->text('push_token');$t->string('token_hash',64)->unique();$t->timestamps();
        });
        Schema::create('mobile_google_identities',function(Blueprint $t){
            $t->string('subject',255)->primary();$t->foreignId('user_id')->unique()->constrained()->cascadeOnDelete();
        });
        Schema::create('mobile_reports',function(Blueprint $t){
            $t->id();$t->foreignId('user_id')->constrained()->cascadeOnDelete();$t->foreignId('scan_result_id')->constrained()->cascadeOnDelete();
            $t->string('category',30);$t->string('expected_verdict',30)->nullable();$t->string('status',20)->default('pending');$t->timestamps();
            $t->unique(['user_id','scan_result_id','category']);
        });
    }
    public function down(): void {Schema::dropIfExists('mobile_reports');Schema::dropIfExists('mobile_devices');Schema::dropIfExists('mobile_google_identities');Schema::dropIfExists('personal_access_tokens');}
};
