<?php

namespace Tests;

use Illuminate\Contracts\Console\Kernel;
use Illuminate\Foundation\Testing\TestCase as FrameworkTestCase;
use Illuminate\Support\Facades\DB;

abstract class TestCase extends FrameworkTestCase
{
    /** Explicit precondition for export-content tests; reauthentication itself is tested separately. */
    protected function verifiedExportSession(\App\Models\User $user): void
    {
        $user->forceFill(['provider'=>'google','provider_id'=>$user->provider_id ?: 'fixture-'.$user->id,'email_verified_at'=>now()])->save();
        $this->withSession(['data_rights.confirmed'=>['user_id'=>$user->id,'at'=>now()->timestamp]]);
    }
    private ?string $testSchema = null;

    public function createApplication()
    {
        $app = require __DIR__.'/../bootstrap/app.php';
        $app->make(Kernel::class)->bootstrap();
        return $app;
    }

    protected function setUp(): void
    {
        parent::setUp();
        // Synthetic, process-local test fixture; never modify real .env or bridge credentials.
        config(['services.engine_secret'=>'synthetic-bridge-secret-for-isolated-tests']);
        $this->assertIsolatedDatabase();
        if (config('database.default') === 'pgsql') {
            $this->testSchema = 'amanlink_test_'.bin2hex(random_bytes(12));
            $connection = DB::connection('pgsql');
            $connection->statement('CREATE SCHEMA "'.$this->testSchema.'"');
            config(['database.connections.pgsql.search_path' => $this->testSchema]);
            // Reconnect so Schema Builder and SQL share the same configured search path.
            DB::purge('pgsql');
            DB::connection('pgsql')->getPdo();
        }
    }

    protected function assertIsolatedDatabase(): void
    {
        $this->assertTrue(app()->environment('testing'), 'Tests require APP_ENV=testing.');
        $driver = config('database.default');
        if ($driver === 'sqlite') {
            $this->assertSame(':memory:', config('database.connections.sqlite.database'), 'Never run tests on a live SQLite file.');
        } else {
            $this->assertSame('pgsql', $driver);
            $this->assertSame('1', getenv('AMANLINK_POSTGRES_TESTS'), 'PostgreSQL tests require explicit opt-in.');
            $this->assertSame('amanlink_testing', config('database.connections.pgsql.database'));
            $this->assertEmpty(config('database.connections.pgsql.url'), 'Connection URLs must not override the test database.');
        }
    }

    protected function tearDown(): void
    {
        try {
            if ($this->testSchema && preg_match('/^amanlink_test_[0-9a-f]{24}$/D', $this->testSchema)) {
                $connection = DB::connection('pgsql');
                while ($connection->transactionLevel() > 0) $connection->rollBack();
                $connection->statement('SET search_path TO public');
                $connection->statement('DROP SCHEMA "'.$this->testSchema.'" CASCADE');
                $this->testSchema = null;
            }
        } finally {
            parent::tearDown();
        }
    }
}
