using System.Linq;
using NUnit.Framework;
using TMPro;

namespace BusReplay.Tests
{
    public class ReplayFontTests
    {
        [Test]
        public void Default_font_has_baked_Polish_and_control_glyphs_without_dynamic_fallback()
        {
            var font = TMP_Settings.defaultFontAsset;
            Assert.AreEqual(AtlasPopulationMode.Static, font.atlasPopulationMode);
            foreach (char character in "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ→—×")
            {
                var entry = font.characterTable.SingleOrDefault(c => c.unicode == character);
                Assert.IsNotNull(entry, "Missing baked glyph: " + character);
                Assert.Greater(entry.glyph.glyphRect.width, 0, "Empty glyph: " + character);
                Assert.Greater(entry.glyph.glyphRect.height, 0, "Empty glyph: " + character);
                var rect = entry.glyph.glyphRect;
                var pixels = font.atlasTextures[entry.glyph.atlasIndex]
                    .GetPixels(rect.x, rect.y, rect.width, rect.height);
                Assert.IsTrue(pixels.Any(p => p.a > .5f), "Blank atlas region: " + character);
            }
        }
    }
}
