using CUE4Parse.FileProvider;
using CUE4Parse.UE4.Versions;
using CUE4Parse.UE4.Assets;
using System.Security.Cryptography;

if (args.Length != 1 || !File.Exists(Path.Combine(args[0], "Chelny_Mira_1_P.pak")))
    throw new ArgumentException("Expected a stage directory with Chelny_Mira_1_P.pak.");
bool loadedCity = false;
bool loadedRegion = false;
int inspected = 0;
using var provider = new DefaultFileProvider(new DirectoryInfo(args[0]), SearchOption.TopDirectoryOnly, new VersionContainer(EGame.GAME_UE5_8), StringComparer.OrdinalIgnoreCase);
provider.Initialize();
var mounted = provider.Mount();
Console.WriteLine($"mounted {mounted}, files {provider.Files.Count}");
if(mounted<1) throw new Exception("mount did not succeed");
foreach (var key in provider.Files.Keys.Distinct(StringComparer.OrdinalIgnoreCase)) {
    var file = provider.Files[key];
    if(!key.Contains("Location_CityDriveUnion.umap") && !key.Contains("/Regions/Chelny/") && !key.Contains("WBP_SandboxSettings_Location.") && !key.Contains("T_Map_8k_Dem_900k.") && !key.Contains("Location_CityDriveUnion.uexp") && !key.Contains("/Common/Chelny/")) continue;
    if(key.Contains("InventoryInteractionActorsSettings")) continue;
    var bytes = file.Read();
    Console.WriteLine($"{key} {bytes.Length} {Convert.ToHexString(SHA256.HashData(bytes))}");
    if(!key.EndsWith(".umap") && !key.EndsWith(".uasset"))continue;
    using var ar = new CUE4Parse.UE4.Readers.FByteArchive(key, bytes, new VersionContainer(EGame.GAME_UE5_8));
    var p = new CUE4Parse.UE4.Objects.UObject.FPackageFileSummary(ar);
    Console.WriteLine($"imports {p.ImportCount} exports {p.ExportCount} names {p.NameCount} data {p.BulkDataStartOffset} header {p.TotalHeaderSize}");
    if(p.TotalHeaderSize!=bytes.Length)throw new Exception("Bad size");
    if(key.EndsWith(".umap") && p.ExportCount<9200) throw new Exception("Base package detected");
    loadedCity |= key.EndsWith("Location_CityDriveUnion.umap", StringComparison.OrdinalIgnoreCase);
    loadedRegion |= key.EndsWith("DA_SandboxRegion_Chelny.uasset", StringComparison.OrdinalIgnoreCase);
    inspected++;
}
if(!loadedCity || !loadedRegion) throw new Exception("City or Chelny menu asset missing.");
Console.WriteLine($"OK • {inspected} package headers checked.");
