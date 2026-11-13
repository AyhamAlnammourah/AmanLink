<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
return new class extends Migration {
    public function up(): void {
        Schema::table('users', function(Blueprint $t){$t->unsignedSmallInteger('font_scale')->default(100);$t->boolean('simple_mode')->default(false);$t->boolean('auto_read')->default(false);$t->boolean('caregiver_complete')->default(false);$t->timestamp('deletion_requested_at')->nullable();$t->softDeletes();});
        Schema::create('community_reports', function(Blueprint $t){$t->id();$t->string('category',20);$t->text('target');$t->string('target_hash',64)->index();$t->text('description');$t->string('status',20)->default('pending');$t->timestamps();});
        Schema::create('learning_attempts', function(Blueprint $t){$t->id();$t->foreignId('user_id')->constrained()->cascadeOnDelete();$t->string('question_id',30);$t->boolean('correct');$t->timestamps();$t->unique(['user_id','question_id']);});
    }
    public function down(): void {Schema::dropIfExists('learning_attempts');Schema::dropIfExists('community_reports');Schema::table('users',fn(Blueprint $t)=>$t->dropColumn(['font_scale','simple_mode','auto_read','caregiver_complete','deletion_requested_at','deleted_at']));}
};
