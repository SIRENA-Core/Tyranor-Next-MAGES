package com.tyranor.next.impacto;

import android.content.Intent;
import android.os.Bundle;
import android.os.Process;
import android.util.Log;
import android.widget.Toast;

import com.committeeofzero.impacto.ImpactoActivity;

import java.io.File;
import java.io.IOException;

/**
 * Tyranor host around upstream's {@link ImpactoActivity} (its Java layer is used as shipped; engine changes live in the
 * patch series, not here). It only overrides methods upstream already exposes as public or protected hooks:
 * <ul>
 *   <li>{@code getArguments()}: the engine's own {@code -g -bp -gc -uc} command line, no {@code args.txt};</li>
 *   <li>{@code getChosenDirectory()}: the per-game data root instead of the user-picked folder;</li>
 *   <li>{@code chooseDirectory()} / {@code resetChosenDir()}: the folder is owned by the host, so the engine's
 *       picker is disabled and a reset is a no-op;</li>
 *   <li>after {@code onCreate}, the on-screen keys and virtual mouse ({@link TouchControls}) are added to SDL's
 *       protected layout; they only send ordinary keyboard and mouse events into SDL.</li>
 * </ul>
 * Native code calls the last three through JNI on the activity object, so these overrides are what it sees.
 * Not exported; started only by {@link ImpactoLaunchActivity} after validation.
 */
public final class TyranorImpactoActivity extends ImpactoActivity {
    private static final String TAG = "ImpactoHost";
    /** Set once per process: from then on an engine may be running, and the save link must not change under it. */
    private static boolean savesPrepared;

    private ImpactoRequest request;
    private File externalFilesDir;
    private File internalFilesDir;
    private TouchControls touchControls;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        externalFilesDir = getExternalFilesDir(null);
        internalFilesDir = getFilesDir();
        request = ImpactoIntents.read(getIntent());
        if (request != null && !savesPrepared) {
            savesPrepared = true;
            prepareSaves();
        }
        super.onCreate(savedInstanceState);
        // Touch-only devices cannot reach Auto, Skip, quick save or the system menu otherwise (see TouchControls).
        if (getIntent().getBooleanExtra(ImpactoSettings.EXTRA_TOUCH_CONTROLS, true)) {
            touchControls = TouchControls.attach(this, mLayout);
        }
    }

    /**
     * Makes the engine save into the game folder. Done here and not in {@link ImpactoLaunchActivity}: this is the only
     * process the engine runs in and it has not started yet, so no running game can be writing these files.
     */
    private void prepareSaves() {
        File root = ImpactoRequest.dataRoot(internalFilesDir, request.gameKey);
        try {
            ImpactoSaveDir.Result result = ImpactoSaveDir.prepare(new File(request.gameDir), request.profile, root,
                    ImpactoSaveDir.engineSaveDir(internalFilesDir, root, request.profile));
            if (!result.inGameDir) {
                Log.w(TAG, "Saving to private storage, the game folder is unusable", result.reason);
                Toast.makeText(this, R.string.saves_fallback, Toast.LENGTH_LONG).show();
            } else if (result.keptBoth) {
                Log.w(TAG, "Private saves differ from the game folder's; both were kept there");
                Toast.makeText(this, R.string.saves_kept_both, Toast.LENGTH_LONG).show();
            }
        } catch (IOException | RuntimeException e) {
            Log.e(TAG, "Could not prepare the save directory", e);
            Toast.makeText(this, R.string.saves_unavailable, Toast.LENGTH_LONG).show();
        }
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus && touchControls != null) {
            touchControls.refresh();
        }
    }

    @Override
    protected void onPause() {
        if (touchControls != null) {
            touchControls.release();
        }
        super.onPause();
    }

    @Override
    protected String[] getArguments() {
        if (request == null || externalFilesDir == null) {
            return new String[0];
        }
        // basepaths.lua is written by ImpactoActivity.updateBasePaths() into the external files directory.
        return new String[] {
                "-g", request.profile,
                "-bp", new File(externalFilesDir, "basepaths.lua").getAbsolutePath(),
                "-gc", new File(externalFilesDir, "gamedefinitions.lua").getAbsolutePath(),
                "-uc", new File(ImpactoRequest.dataRoot(internalFilesDir, request.gameKey), "userconfig.toml")
                        .getAbsolutePath(),
        };
    }

    @Override
    public String getChosenDirectory() {
        if (request != null) {
            // Internal per-game root holding gamedata/<profile> (a link to the game folder), patches/ and the link
            // to the saves (see ImpactoSaveDir).
            return ImpactoRequest.dataRoot(internalFilesDir, request.gameKey).getAbsolutePath();
        }
        return externalFilesDir != null ? externalFilesDir.getAbsolutePath() : super.getChosenDirectory();
    }

    @Override
    public void chooseDirectory() {
        // The game folder is chosen in Tyranor Next; the upstream folder picker stays disabled.
    }

    @Override
    public void resetChosenDir() {
        // Nothing to reset: the data root is derived from the launch request, not from saved preferences.
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        ImpactoRequest next = ImpactoIntents.read(intent);
        if (next != null && request != null && !next.gameKey.equals(request.gameKey)) {
            // One engine instance per process: do not swap games under a running native thread.
            Toast.makeText(this, R.string.another_game_running, Toast.LENGTH_LONG).show();
        }
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        if (isFinishing()) {
            // SDL keeps process-wide native state; end the process so the next launch starts clean. This activity
            // runs in its own ":game" process, so the launcher and the Tyranor Next hand-off are not affected.
            Process.killProcess(Process.myPid());
        }
    }
}
