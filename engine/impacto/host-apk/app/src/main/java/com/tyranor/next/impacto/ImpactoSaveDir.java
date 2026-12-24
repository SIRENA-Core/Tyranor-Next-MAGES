package com.tyranor.next.impacto;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.channels.Channels;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.FileVisitResult;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.SimpleFileVisitor;
import java.nio.file.StandardCopyOption;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.BasicFileAttributes;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Keeps the saves in the game folder, {@code <game>/savedata/MAGES/<profile>/}, by turning the directory the engine
 * writes to into a symbolic link. Pure Java, so it can be unit tested on the JVM.
 *
 * <p>Per game, inside the private data root:
 * <ul>
 *   <li>{@code saves/<profile>}: the link the engine follows (a real directory up to host 0.4.9);</li>
 *   <li>{@code saves-fallback/<profile>}: the saves while the game folder cannot be written, with
 *       {@code <profile>.baseline} listing the files that were identical in the game folder when that started;</li>
 *   <li>{@code saves-backup/}: directories whose content has been carried over; never read again.</li>
 * </ul>
 * A private directory is moved to the backup only after every file was copied and verified, and the copy step can be
 * repeated, so being killed at any point only means the next launch does it again. Must run while no engine does.
 */
final class ImpactoSaveDir {
    static final String FALLBACK_DIR = "saves-fallback";
    static final String BACKUP_DIR = "saves-backup";
    private static final String[] PARENTS = {"savedata", "MAGES"};
    private static final String TEMP_PREFIX = ".tyn-migrate-";

    /** What the player has to be told about. */
    static final class Result {
        /** False: the game folder is unusable and the saves are in the private fallback directory. */
        final boolean inGameDir;
        /** Private saves that differ from the ones in the game folder were put next to them under another name. */
        final boolean keptBoth;
        /** Why the game folder was not used, for the log. */
        final IOException reason;

        Result(boolean inGameDir, boolean keptBoth, IOException reason) {
            this.inGameDir = inGameDir;
            this.keptBoth = keptBoth;
            this.reason = reason;
        }
    }

    private final Path gameDir;
    private final String profile;
    private final Path link;
    private final Path fallback;
    private final Path baseline;
    private final Path backups;

    private ImpactoSaveDir(Path gameDir, String profile, Path root, Path link) {
        this.gameDir = gameDir;
        this.profile = profile;
        this.link = link;
        this.fallback = root.resolve(FALLBACK_DIR).resolve(profile);
        this.baseline = root.resolve(FALLBACK_DIR).resolve(profile + ".baseline");
        this.backups = root.resolve(BACKUP_DIR);
    }

    /**
     * The directory the engine uses for this profile. All profiles use {@code RootSavesDir/<profile>} except
     * {@code mo6tw}, whose upstream path is relative to the working directory (the internal files directory).
     */
    static File engineSaveDir(File filesDir, File root, String profile) {
        return profile.equals("mo6tw")
                ? new File(filesDir, "resources/mo6tw/savedata")
                : new File(new File(root, "saves"), profile);
    }

    /** @throws IOException when not even the private fallback could be set up; existing saves are left alone. */
    static Result prepare(File gameDir, String profile, File root, File engineSaveDir) throws IOException {
        return new ImpactoSaveDir(gameDir.toPath(), profile, root.toPath(), engineSaveDir.toPath()).prepare();
    }

    private Result prepare() throws IOException {
        Path target = null;
        IOException reason;
        try {
            target = openTarget();
            probeWritable(target);
            boolean keptBoth = adopt(link, target, Collections.emptyMap());
            keptBoth |= adopt(fallback, target, readBaseline());
            Files.deleteIfExists(baseline);
            pointLinkAt(target);
            return new Result(true, keptBoth, null);
        } catch (IOException e) {
            reason = e;
        }
        startFallback(target);
        pointLinkAt(fallback);
        return new Result(false, false, reason);
    }

    // ---- the directory in the game folder

    /** Creates the target one level at a time, refusing any level that leads out of the game folder. */
    private Path openTarget() throws IOException {
        Path gameReal = gameDir.toRealPath();
        Path dir = gameDir;
        for (String name : new String[] {PARENTS[0], PARENTS[1], profile}) {
            dir = dir.resolve(name);
            openInside(dir, gameReal);
        }
        return dir;
    }

    private static void openInside(Path dir, Path rootReal) throws IOException {
        if (!Files.exists(dir, LinkOption.NOFOLLOW_LINKS)) {
            Files.createDirectory(dir);
        }
        Path real = dir.toRealPath();
        if (!real.startsWith(rootReal) || real.equals(rootReal)) {
            throw new IOException("save directory leaves the game folder: " + dir);
        }
        if (!Files.isDirectory(real)) {
            throw new IOException("not a directory: " + dir);
        }
    }

    private static void probeWritable(Path dir) throws IOException {
        Path probe = Files.createTempFile(dir, TEMP_PREFIX, ".tmp");
        try {
            Files.write(probe, new byte[] {1});
        } finally {
            Files.deleteIfExists(probe);
        }
    }

    // ---- carrying private saves over

    /**
     * Copies what {@code source} holds into {@code target} and then retires {@code source}. A file already in the
     * target stays, unless it is still the one the fallback started from ({@code unchangedSince}); otherwise the
     * private version is put next to it under another name.
     *
     * @return whether such a second version was written
     */
    private boolean adopt(Path source, Path target, Map<String, String> unchangedSince) throws IOException {
        if (!isRealDirectory(source)) {
            return false;
        }
        Path targetReal = target.toRealPath();
        boolean keptBoth = false;
        for (String name : files(source)) {
            Path from = source.resolve(name);
            Path to = target.resolve(name);
            openParents(target, to, targetReal);
            if (Files.exists(to, LinkOption.NOFOLLOW_LINKS)) {
                String ours = hash(from);
                String theirs = hash(to);
                if (ours.equals(theirs)) {
                    continue;
                }
                if (!theirs.equals(unchangedSince.get(name))) {
                    to = to.resolveSibling(to.getFileName() + ".private-" + ours.substring(0, 8));
                    keptBoth = true;
                    if (Files.exists(to, LinkOption.NOFOLLOW_LINKS)) {
                        continue;
                    }
                }
            }
            copyVerified(from, to);
        }
        retire(source);
        return keptBoth;
    }

    private static void openParents(Path target, Path file, Path targetReal) throws IOException {
        Path dir = target;
        for (Path part : target.relativize(file.getParent())) {
            if (!part.toString().isEmpty()) {
                dir = dir.resolve(part);
                openInside(dir, targetReal);
            }
        }
    }

    /** Copies through a temporary name in the same directory, so a partial file never carries the final name. */
    private static void copyVerified(Path from, Path to) throws IOException {
        Path temp = to.resolveSibling(TEMP_PREFIX + to.getFileName() + ".tmp");
        Files.deleteIfExists(temp);
        try {
            try (InputStream in = Files.newInputStream(from);
                 FileChannel channel = FileChannel.open(temp, StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE);
                 OutputStream out = Channels.newOutputStream(channel)) {
                byte[] buffer = new byte[65536];
                int n;
                while ((n = in.read(buffer)) != -1) {
                    out.write(buffer, 0, n);
                }
                channel.force(true);
            }
            if (!hash(temp).equals(hash(from))) {
                throw new IOException("copy differs from the original: " + to);
            }
            try {
                Files.setLastModifiedTime(temp, Files.getLastModifiedTime(from));
            } catch (IOException ignored) {
                // The date is a nicety; some shared storage refuses to set it.
            }
            Files.move(temp, to, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(temp);
        }
    }

    /** Moves a directory that is no longer needed to the backups; an empty one is simply removed. */
    private void retire(Path dir) throws IOException {
        if (files(dir).isEmpty()) {
            deleteTree(dir);
            return;
        }
        Files.createDirectories(backups);
        long stamp = System.currentTimeMillis();
        Path backup = backups.resolve(profile + "-" + stamp);
        while (Files.exists(backup, LinkOption.NOFOLLOW_LINKS)) {
            backup = backups.resolve(profile + "-" + ++stamp);
        }
        Files.move(dir, backup, StandardCopyOption.ATOMIC_MOVE);
    }

    // ---- fallback

    /** @param target the directory in the game folder if it could at least be opened, else null */
    private void startFallback(Path target) throws IOException {
        Files.createDirectories(fallback.getParent());
        if (isRealDirectory(fallback)) {
            // Already in use. A real directory at the engine's path as well only happens if someone put it there.
            if (isRealDirectory(link)) {
                adopt(link, fallback, Collections.emptyMap());
            }
            return;
        }
        if (isRealDirectory(link)) {
            writeBaseline(link, target);
            Files.move(link, fallback, StandardCopyOption.ATOMIC_MOVE);
            return;
        }
        // Continue from the saves in the game folder if they can be read. Built aside: a half copy is never used.
        Path building = fallback.resolveSibling(profile + ".building");
        deleteTree(building);
        Files.createDirectory(building);
        if (target != null) {
            for (String name : files(target)) {
                Path to = building.resolve(name);
                Files.createDirectories(to.getParent());
                copyVerified(target.resolve(name), to);
            }
        }
        writeBaseline(building, target);
        Files.move(building, fallback, StandardCopyOption.ATOMIC_MOVE);
    }

    private void writeBaseline(Path dir, Path target) throws IOException {
        List<String> lines = new ArrayList<>();
        if (target != null) {
            for (String name : files(dir)) {
                Path other = target.resolve(name);
                if (Files.isRegularFile(other, LinkOption.NOFOLLOW_LINKS)) {
                    try {
                        String hash = hash(other);
                        if (hash.equals(hash(dir.resolve(name)))) {
                            lines.add(hash + " " + name);
                        }
                    } catch (IOException ignored) {
                        // Unreadable: without an entry both versions are kept later.
                    }
                }
            }
        }
        Files.write(baseline, lines, StandardCharsets.UTF_8);
    }

    private Map<String, String> readBaseline() throws IOException {
        Map<String, String> hashes = new HashMap<>();
        if (Files.isRegularFile(baseline)) {
            for (String line : Files.readAllLines(baseline, StandardCharsets.UTF_8)) {
                int space = line.indexOf(' ');
                if (space > 0) {
                    hashes.put(line.substring(space + 1), line.substring(0, space));
                }
            }
        }
        return hashes;
    }

    // ---- helpers

    private void pointLinkAt(Path target) throws IOException {
        if (Files.isSymbolicLink(link)) {
            if (Files.readSymbolicLink(link).equals(target)) {
                return;
            }
            Files.delete(link);
        }
        Files.createDirectories(link.getParent());
        Files.createSymbolicLink(link, target);
    }

    private static boolean isRealDirectory(Path path) {
        return Files.isDirectory(path, LinkOption.NOFOLLOW_LINKS);
    }

    /** Relative names of the files worth carrying over: no links, unfinished writes or one-shot debug commands. */
    private static List<String> files(Path dir) throws IOException {
        List<String> names = new ArrayList<>();
        Files.walkFileTree(dir, new SimpleFileVisitor<Path>() {
            @Override
            public FileVisitResult visitFile(Path file, BasicFileAttributes attributes) {
                String name = file.getFileName().toString();
                if (attributes.isRegularFile() && !name.endsWith(".tmp") && !name.equals("debug-cmd.txt")) {
                    names.add(dir.relativize(file).toString());
                }
                return FileVisitResult.CONTINUE;
            }
        });
        Collections.sort(names);
        return names;
    }

    private static void deleteTree(Path dir) throws IOException {
        if (!isRealDirectory(dir)) {
            return;
        }
        Files.walkFileTree(dir, new SimpleFileVisitor<Path>() {
            @Override
            public FileVisitResult visitFile(Path file, BasicFileAttributes attributes) throws IOException {
                Files.delete(file);
                return FileVisitResult.CONTINUE;
            }

            @Override
            public FileVisitResult postVisitDirectory(Path visited, IOException error) throws IOException {
                if (error != null) {
                    throw error;
                }
                Files.delete(visited);
                return FileVisitResult.CONTINUE;
            }
        });
    }

    private static String hash(Path file) throws IOException {
        try (InputStream in = Files.newInputStream(file)) {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] buffer = new byte[65536];
            int n;
            while ((n = in.read(buffer)) != -1) {
                digest.update(buffer, 0, n);
            }
            StringBuilder hex = new StringBuilder();
            for (byte b : digest.digest()) {
                hex.append(String.format(Locale.ROOT, "%02x", b & 0xFF));
            }
            return hex.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
