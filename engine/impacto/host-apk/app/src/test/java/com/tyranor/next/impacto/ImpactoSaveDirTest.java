package com.tyranor.next.impacto;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Assume;
import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.Closeable;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.AclEntry;
import java.nio.file.attribute.AclEntryPermission;
import java.nio.file.attribute.AclEntryType;
import java.nio.file.attribute.AclFileAttributeView;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

public class ImpactoSaveDirTest {
    private static final String PROFILE = "sg0-pc";
    private static final String SAVE = "SYSTEM.DAT";

    @Rule
    public TemporaryFolder temp = new TemporaryFolder();

    private Path game;
    private Path root;
    private Path link;
    private Path target;

    @Before
    public void setUp() throws IOException {
        game = temp.newFolder("game").toPath();
        root = temp.newFolder("root").toPath();
        link = root.resolve("saves").resolve(PROFILE);
        target = game.resolve("savedata/MAGES").resolve(PROFILE);
        try {
            Files.delete(Files.createSymbolicLink(root.resolve("probe"), game));
        } catch (UnsupportedOperationException | IOException e) {
            Assume.assumeNoException("symbolic links unavailable on this host", e);
        }
    }

    private ImpactoSaveDir.Result prepare() throws IOException {
        return ImpactoSaveDir.prepare(game.toFile(), PROFILE, root.toFile(), link.toFile());
    }

    private static void write(Path file, String text) throws IOException {
        Files.createDirectories(file.getParent());
        Files.write(file, text.getBytes(StandardCharsets.UTF_8));
    }

    private static String read(Path file) throws IOException {
        return new String(Files.readAllBytes(file), StandardCharsets.UTF_8);
    }

    private static List<String> names(Path dir) throws IOException {
        if (!Files.isDirectory(dir)) {
            return java.util.Collections.emptyList();
        }
        try (Stream<Path> files = Files.list(dir)) {
            return files.map(p -> p.getFileName().toString()).sorted().collect(Collectors.toList());
        }
    }

    private Path onlyBackup() throws IOException {
        List<String> backups = names(root.resolve(ImpactoSaveDir.BACKUP_DIR));
        assertEquals(1, backups.size());
        return root.resolve(ImpactoSaveDir.BACKUP_DIR).resolve(backups.get(0));
    }

    /** A file where the folder has to go makes the game folder unusable without depending on permissions. */
    private Path blockTarget() throws IOException {
        Path moved = game.resolve("moved");
        if (Files.exists(game.resolve("savedata"))) {
            Files.move(game.resolve("savedata"), moved);
        }
        write(game.resolve("savedata"), "in the way");
        return moved;
    }

    private void unblockTarget() throws IOException {
        Files.delete(game.resolve("savedata"));
        if (Files.exists(game.resolve("moved"))) {
            Files.move(game.resolve("moved"), game.resolve("savedata"));
        }
    }

    /** The folder can be read but not written: an ACL on Windows, the mode elsewhere (which root ignores). */
    private Closeable makeReadOnly() throws IOException {
        AclFileAttributeView view = Files.getFileAttributeView(target, AclFileAttributeView.class);
        if (view == null) {
            Assume.assumeTrue(target.toFile().setWritable(false) && !Files.isWritable(target));
            return () -> assertTrue(target.toFile().setWritable(true));
        }
        List<AclEntry> before = view.getAcl();
        List<AclEntry> denied = new ArrayList<>(before);
        denied.add(0, AclEntry.newBuilder().setType(AclEntryType.DENY).setPrincipal(view.getOwner())
                .setPermissions(AclEntryPermission.ADD_FILE).build());
        view.setAcl(denied);
        return () -> view.setAcl(before);
    }

    @Test
    public void newSavesLandInTheGameFolder() throws IOException {
        assertTrue(prepare().inGameDir);
        assertEquals(target, Files.readSymbolicLink(link));
        // What the engine does: create subfolders, write a temporary file and rename it, all through the link.
        write(link.resolve("jpn/SYSTEM.DAT.tmp"), "new");
        Files.move(link.resolve("jpn/SYSTEM.DAT.tmp"), link.resolve("jpn/SYSTEM.DAT"));
        assertEquals("new", read(target.resolve("jpn/SYSTEM.DAT")));
        assertFalse(Files.exists(root.resolve(ImpactoSaveDir.BACKUP_DIR)));
    }

    @Test
    public void originalSavesInSavedataAreNotTouched() throws IOException {
        write(game.resolve("savedata/SYSTEM.DAT"), "steam");
        write(link.resolve(SAVE), "ours");
        prepare();
        assertEquals("steam", read(game.resolve("savedata/SYSTEM.DAT")));
        assertEquals("ours", read(target.resolve(SAVE)));
    }

    @Test
    public void legacySavesMoveOnceAndAreBackedUp() throws IOException {
        write(link.resolve(SAVE), "old");
        write(link.resolve("jpn/THUMB.DAT"), "thumb");
        write(link.resolve("debug-cmd.txt"), "skip 1");
        ImpactoSaveDir.Result result = prepare();
        assertTrue(result.inGameDir);
        assertFalse(result.keptBoth);
        assertTrue(Files.isSymbolicLink(link));
        assertEquals("old", read(link.resolve(SAVE)));
        assertEquals("thumb", read(target.resolve("jpn/THUMB.DAT")));
        assertFalse(Files.exists(target.resolve("debug-cmd.txt")));
        assertEquals("old", read(onlyBackup().resolve(SAVE)));
    }

    @Test
    public void deletedSavesStayDeleted() throws IOException {
        write(link.resolve(SAVE), "old");
        prepare();
        Files.delete(target.resolve(SAVE));
        prepare();
        assertFalse(Files.exists(target.resolve(SAVE)));
        // The whole folder removed: recreated empty, so the link does not dangle.
        Files.delete(target);
        assertTrue(prepare().inGameDir);
        assertEquals(0, names(target).size());
        onlyBackup();
    }

    @Test
    public void existingSavesInTheGameFolderAreNotOverwritten() throws IOException {
        write(target.resolve(SAVE), "game folder");
        write(link.resolve(SAVE), "private");
        write(link.resolve("OTHER.DAT"), "missing");
        assertTrue(prepare().keptBoth);
        assertEquals("game folder", read(target.resolve(SAVE)));
        assertEquals("missing", read(target.resolve("OTHER.DAT")));
        List<String> names = names(target);
        assertEquals(3, names.size());
        assertTrue(names.get(2), names.get(2).startsWith(SAVE + ".private-"));
        assertEquals("private", read(target.resolve(names.get(2))));
        assertFalse(prepare().keptBoth);
        assertEquals(names, names(target));
    }

    @Test
    public void interruptedCopyIsFinishedNextTime() throws IOException {
        // Killed after the first file and halfway through the second.
        write(link.resolve("A.DAT"), "a");
        write(link.resolve("B.DAT"), "bbbb");
        write(target.resolve("A.DAT"), "a");
        write(target.resolve(".tyn-migrate-B.DAT.tmp"), "bb");
        assertFalse(prepare().keptBoth);
        assertEquals(java.util.Arrays.asList("A.DAT", "B.DAT"), names(target));
        assertEquals("bbbb", read(target.resolve("B.DAT")));
    }

    @Test
    public void killedBeforeTheLinkWasMade() throws IOException {
        write(link.resolve(SAVE), "old");
        prepare();
        Files.delete(link);
        write(target.resolve(SAVE), "newer");
        assertTrue(prepare().inGameDir);
        assertEquals("newer", read(link.resolve(SAVE)));
        onlyBackup();
    }

    @Test
    public void legacySavesSurviveAnUnusableGameFolder() throws IOException {
        write(link.resolve(SAVE), "old");
        blockTarget();
        ImpactoSaveDir.Result result = prepare();
        assertFalse(result.inGameDir);
        assertEquals("old", read(link.resolve(SAVE)));
        write(link.resolve(SAVE), "played on");
        assertFalse(prepare().inGameDir);
        assertEquals("played on", read(link.resolve(SAVE)));
        unblockTarget();
        assertTrue(prepare().inGameDir);
        assertEquals("played on", read(target.resolve(SAVE)));
        assertEquals("played on", read(onlyBackup().resolve(SAVE)));
        assertFalse(Files.exists(root.resolve(ImpactoSaveDir.FALLBACK_DIR).resolve(PROFILE)));
    }

    @Test
    public void readOnlyFolderContinuesFromItsSavesAndCatchesUp() throws IOException {
        prepare();
        write(target.resolve(SAVE), "before");
        try (Closeable ignored = makeReadOnly()) {
            assertFalse(prepare().inGameDir);
            assertEquals("before", read(link.resolve(SAVE)));
            write(link.resolve(SAVE), "during");
        }
        ImpactoSaveDir.Result result = prepare();
        assertTrue(result.inGameDir);
        assertFalse(result.keptBoth);
        assertEquals("during", read(target.resolve(SAVE)));
    }

    @Test
    public void migrationThatFailsHalfwayKeepsTheLaterProgress() throws IOException {
        write(link.resolve(SAVE), "old");
        write(link.resolve("jpn/X.DAT"), "x");
        write(target.resolve("jpn"), "a file where a folder is needed");
        assertFalse(prepare().inGameDir);
        assertEquals("old", read(target.resolve(SAVE))); // copied before the failure
        write(link.resolve(SAVE), "during");
        Files.delete(target.resolve("jpn"));
        ImpactoSaveDir.Result result = prepare();
        assertTrue(result.inGameDir);
        assertFalse(result.keptBoth);
        assertEquals("during", read(target.resolve(SAVE)));
        assertEquals("x", read(target.resolve("jpn/X.DAT")));
    }

    @Test
    public void bothVersionsAreKeptWhenTheGameFolderChangedDuringTheFallback() throws IOException {
        prepare();
        write(target.resolve(SAVE), "before");
        blockTarget();
        assertFalse(prepare().inGameDir);
        write(link.resolve(SAVE), "during");
        unblockTarget();
        write(target.resolve(SAVE), "changed elsewhere");
        assertTrue(prepare().keptBoth);
        assertEquals("changed elsewhere", read(target.resolve(SAVE)));
        assertEquals("during", read(target.resolve(names(target).get(1))));
    }

    @Test
    public void refusesLinksOutOfTheGameFolder() throws IOException {
        Path outside = temp.newFolder("outside").toPath();
        Files.createSymbolicLink(game.resolve("savedata"), outside);
        write(link.resolve(SAVE), "old");
        assertFalse(prepare().inGameDir);
        assertEquals(0, names(outside).size());
        assertEquals("old", read(link.resolve(SAVE)));
        Files.delete(game.resolve("savedata"));

        Files.createDirectories(target);
        Files.createSymbolicLink(target.resolve("jpn"), outside);
        write(link.resolve("jpn/X.DAT"), "x");
        assertFalse(prepare().inGameDir);
        assertEquals(0, names(outside).size());
        assertEquals("x", read(link.resolve("jpn/X.DAT")));
    }

    @Test
    public void engineDirectoryPerProfile() {
        File files = new File("/data/files");
        File gameRoot = new File(files, "games/key");
        for (String profile : ImpactoRequest.PROFILES) {
            File expected = profile.equals("mo6tw")
                    ? new File(files, "resources/mo6tw/savedata") : new File(gameRoot, "saves/" + profile);
            assertEquals(expected, ImpactoSaveDir.engineSaveDir(files, gameRoot, profile));
        }
    }
}
