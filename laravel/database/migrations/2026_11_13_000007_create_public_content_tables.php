<?php
use Illuminate\Database\Migrations\Migration;use Illuminate\Database\Schema\Blueprint;use Illuminate\Support\Facades\Schema;
return new class extends Migration {
 public function up():void {Schema::create('platform_settings',function(Blueprint $t){$t->id();$t->string('key')->unique();$t->text('value')->nullable();$t->timestamps();});Schema::create('team_members',function(Blueprint $t){$t->id();$t->string('name_ar',120);$t->string('name_en',120);$t->string('role_ar',160);$t->string('role_en',160);$t->string('public_email')->nullable();$t->unsignedInteger('sort_order')->default(0);$t->boolean('published')->default(false);$t->timestamps();});}
 public function down():void{Schema::dropIfExists('team_members');Schema::dropIfExists('platform_settings');}
};
