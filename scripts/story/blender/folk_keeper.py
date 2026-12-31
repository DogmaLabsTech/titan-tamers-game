"""The shopkeeper's own head (folk_leaders.py, build_folk.py): his thick black hair, parted near the middle and thrown up and back off an
open forehead, laid lock by lock; his short beard and moustache; his heavy square glasses.

The other heads of hair are one melted shape (folk_hair.py). Here every lock is a tapered band of its own, swept along a line drawn by
hand, over a dark under-hair that no sky shows through; so each keeps its edge, its shine and its loose end. Measured from the
head's middle, as folk_head.py.
"""

import math

import numpy as np

import folk_head as heads
import folk_sdf as sdf
from folk_hair import seen, whole
from folk_head import Face
from folk_mesh import Piece, smooth_normals
from folk_sdf import ease, unit, vec

CENTRE = vec(0.0, -0.012, 0.012)
"""Where the hair is looked at from."""

LOCKS = (
    # kind, half its width and its thickness (mm), its way from root to tip (tenths of a millimetre)
    ("u", 17, 8, ((583, 69, 1266), (828, -114, 1049), (1007, -244, 753), (1144, -300, 413), (1260, -263, 62))),
    ("u", 17, 8, ((507, -263, 1246), (804, -409, 1010), (1015, -481, 670), (1134, -444, 288), (1150, -263, -75))),
    ("u", 15, 8, ((592, -596, 1212), (790, -741, 934), (970, -752, 622), (1109, -645, 300), (1172, -439, 4), (1085, -164, -212))),
    ("u", 16, 8, ((191, -37, 1421), (406, -269, 1303), (673, -362, 1122), (921, -312, 907), (1076, -113, 686))),
    ("u", 16, 9, ((634, 405, 1321), (748, 165, 1155), (924, 57, 924), (1107, 15, 666), (1258, -8, 395), (1355, -33, 99))),
    ("m", 13, 8, ((763, -829, 1160), (942, -961, 821), (1060, -953, 433), (1141, -805, 62), (1052, -553, -245), (1015, -164, -298))),
    ("m", 11, 7, ((765, -962, 1091), (925, -1047, 796), (1035, -1048, 464), (1077, -967, 129), (1050, -805, -177), (988, -563, -418))),
    ("m", 15, 10, ((108, 789, 1068), (345, 659, 1241), (602, 490, 1283), (887, 487, 1125), (1082, 456, 875), (1226, 418, 592))),
    ("m", 14, 10, ((89, 796, 1021), (373, 898, 1132), (666, 816, 1086), (872, 733, 883), (1048, 655, 638), (1106, 473, 405))),
    ("m", 12, 9, ((71, 728, 958), (342, 873, 1066), (618, 1005, 976), (847, 1031, 773), (995, 888, 546), (1097, 634, 407))),
    ("m", 9, 7, ((357, 940, 981), (554, 958, 831), (808, 1015, 616), (890, 880, 444), (850, 597, 337), (1052, 512, 217))),
    ("m", 13, 9, ((1220, 402, 661), (1215, 247, 482), (1286, 89, 314), (1320, -75, 160), (1204, -247, 28))),
    ("m", 11, 8, ((1120, 518, 443), (1198, 413, 245), (1298, 237, 107), (1326, 26, 20), (1192, -180, -23))),
    ("m", 10, 7, ((1115, 485, 328), (1056, 417, 87), (1108, 245, -63), (1159, 18, -153), (1098, -214, -212))),
    ("a", 9, 6, ((938, -64, 920), (1055, -158, 688), (1164, -237, 431), (1208, -263, 161), (1131, -197, -109))),
    ("a", 7, 6, ((231, 875, 1086), (485, 794, 1192), (718, 672, 1118), (921, 603, 938), (1071, 560, 712), (1133, 397, 492))),
    ("a", 6, 5, ((210, 851, 1016), (528, 924, 1085), (760, 920, 943), (932, 846, 704), (1070, 709, 485))),
    ("a", 7, 5, ((919, -530, 817), (1025, -605, 566), (1125, -544, 315), (1175, -392, 84), (1131, -197, -109))),
    ("a", 7, 5, ((763, 647, 367), (973, 557, 175), (1091, 349, -3), (1131, 74, -138), (1109, -215, -198))),
    ("m", 12, 9, ((-162, 642, 1016), (-224, 484, 1218), (-441, 454, 1350), (-693, 404, 1328), (-875, 270, 1204), (-891, 12, 1077))),
    ("m", 13, 10, ((-178, 591, 963), (-361, 596, 1211), (-647, 479, 1255), (-884, 343, 1090), (-1019, 130, 894), (-1013, -237, 869))),
    ("m", 12, 9, ((-198, 582, 924), (-470, 601, 1080), (-752, 495, 1082), (-899, 248, 948), (-977, -42, 765), (-1079, -266, 628))),
    ("m", 12, 9, ((-243, 586, 901), (-528, 528, 922), (-770, 387, 841), (-937, 220, 675), (-1049, 56, 457), (-1154, -92, 234))),
    ("m", 12, 9, ((-630, 551, 950), (-923, 307, 976), (-934, -47, 842), (-1069, -367, 684), (-1195, -661, 509), (-1028, -978, 285))),
    ("m", 13, 8, ((-657, 518, 835), (-862, 431, 628), (-984, 189, 495), (-1077, -79, 363), (-1152, -314, 190), (-1187, -513, -40))),
    ("m", 12, 8, ((-880, 362, 418), (-937, 344, 167), (-1019, 267, -62), (-1100, 120, -266), (-1176, -87, -398), (-1274, -313, -332))),
    ("m", 13, 8, ((-911, 252, 447), (-1005, 176, 176), (-1165, 12, -4), (-1264, -207, -163), (-1255, -459, -309), (-1215, -746, -349))),
    ("m", 12, 8, ((-1027, 52, 407), (-1151, -55, 182), (-1292, -221, -21), (-1352, -442, -165), (-1234, -712, -212))),
    ("u", 12, 8, ((-1024, -164, 611), (-1149, -314, 428), (-1179, -423, 199), (-1195, -510, -48), (-1278, -596, -280))),
    ("u", 14, 8, ((-1126, -463, 577), (-1096, -608, 360), (-1062, -677, 108), (-1081, -705, -149), (-1207, -729, -383))),
    ("m", 10, 7, ((-775, 513, 515), (-914, 424, 229), (-1035, 192, 57), (-1156, -59, -102), (-1292, -208, -349))),
    ("a", 6, 5, ((-663, 568, 1073), (-777, 336, 1241), (-816, 57, 1186), (-859, -224, 1036), (-986, -463, 920))),
    ("a", 6, 5, ((-487, 528, 886), (-844, 357, 911), (-961, 62, 806), (-1025, -251, 620), (-1092, -539, 419), (-999, -862, 303))),
    ("a", 6, 5, ((-956, 302, 476), (-941, 261, 166), (-1078, 125, -87), (-1151, -81, -273), (-946, -330, -383))),
    ("a", 7, 5, ((-987, 169, 509), (-1104, 22, 277), (-1204, -193, 104), (-1266, -427, -65), (-1266, -629, -280))),
    ("u", 16, 8, ((-138, 355, 1487), (-293, 60, 1390), (-485, -222, 1275), (-718, -443, 1132), (-996, -551, 947))),
    ("u", 17, 8, ((-583, 136, 1323), (-523, -261, 1290), (-710, -529, 1123), (-933, -723, 853), (-978, -895, 508))),
    ("m", 13, 8, ((-232, -263, 1503), (-482, -540, 1422), (-700, -723, 1182), (-898, -928, 918), (-981, -1134, 640), (-800, -1261, 303))),
    ("m", 12, 8, ((-291, -397, 1531), (-303, -729, 1464), (-365, -1012, 1289), (-427, -1222, 1033), (-471, -1357, 725), (-534, -1444, 406))),
    ("m", 10, 7, ((-776, -596, 1126), (-869, -824, 1068), (-942, -915, 882), (-984, -946, 638), (-990, -995, 406))),
    ("m", 11, 7, ((-795, -762, 1091), (-932, -982, 964), (-889, -1146, 761), (-797, -1247, 508), (-785, -1278, 234))),
    ("m", 14, 8, ((-207, -299, 1504), (-456, -483, 1430), (-661, -639, 1247), (-807, -822, 1036), (-881, -1087, 873))),
    ("m", 14, 8, ((-108, -535, 1528), (-324, -615, 1343), (-418, -868, 1270), (-453, -1138, 1164), (-486, -1269, 883))),
    ("u", 14, 8, ((-9, -736, 1348), (-41, -907, 1274), (-41, -1056, 1174), (-8, -1181, 1050), (56, -1284, 901))),
    ("m", 11, 8, ((89, -562, 1455), (213, -813, 1383), (291, -996, 1184), (293, -1153, 943), (188, -1326, 739))),
    ("m", 13, 8, ((385, -483, 1571), (585, -691, 1305), (826, -866, 1044), (1027, -933, 735), (1109, -814, 324))),
    ("u", 15, 8, ((394, 6, 1295), (713, -96, 1151), (914, -275, 911), (1042, -455, 608), (1142, -562, 280))),
    ("m", 13, 8, ((491, 142, 1287), (809, 79, 1090), (1025, 57, 784), (1177, -5, 442), (1307, -187, 140))),
    ("m", 10, 7, ((188, -82, 1398), (431, 105, 1436), (641, 264, 1295), (823, 327, 1065), (984, 226, 836))),
    ("m", 13, 9, ((-140, 640, 860), (-81, 548, 1184), (3, 326, 1432), (85, 18, 1545), (153, -320, 1512), (200, -620, 1360))),
    ("m", 13, 9, ((-190, 640, 860), (-260, 528, 1177), (-352, 278, 1402), (-439, -43, 1463), (-501, -375, 1367), (-520, -660, 1180))),
    ("m", 12, 9, ((-160, 600, 900), (-170, 467, 1239), (-165, 190, 1488), (-152, -162, 1550), (-132, -520, 1437), (-100, -820, 1240))),
    ("m", 11, 8, ((-100, 620, 880), (39, 538, 1135), (190, 367, 1344), (322, 117, 1440), (423, -175, 1415), (500, -450, 1320))),
    ("m", 13, 8, ((-940, -480, 220), (-985, -527, -68), (-939, -573, -352), (-834, -617, -624), (-700, -660, -880))),
    ("m", 13, 8, ((940, -480, 200), (984, -529, -84), (937, -575, -366), (826, -619, -634), (680, -660, -880))),
    ("m", 14, 9, ((-174, -1068, 1263), (-231, -1327, 992), (-63, -1401, 690), (206, -1450, 441), (522, -1453, 283), (862, -1302, 234))),
    ("m", 14, 9, ((-75, -835, 1332), (-295, -1147, 1192), (-346, -1361, 886), (-265, -1478, 522), (-73, -1518, 191), (237, -1535, -40))),
    ("m", 12, 8, ((-766, -1342, 303), (-743, -1318, 108), (-664, -1396, -66), (-530, -1470, -180), (-338, -1432, -195))),
    ("m", 13, 8, ((-503, -1497, 371), (-453, -1470, 161), (-392, -1449, -46), (-321, -1434, -251), (-240, -1426, -452))),
    ("m", 12, 8, ((-207, -1460, 303), (-169, -1417, 113), (-157, -1401, -75), (-169, -1412, -264), (-207, -1451, -452))),
    ("m", 13, 8, ((517, -844, 1229), (789, -1019, 1017), (930, -1065, 686), (995, -1018, 309), (1043, -911, -40))),
    ("u", 14, 8, ((-667, -1079, 920), (-813, -1234, 668), (-840, -1230, 364), (-790, -1203, 46), (-700, -1290, -246))),
    ("u", 14, 8, ((484, -1129, 817), (691, -1151, 561), (805, -1182, 257), (857, -1177, -67), (879, -1094, -383))),
    ("m", 12, 8, ((-994, -895, 234), (-994, -902, 22), (-972, -975, -184), (-895, -1088, -344), (-732, -1211, -418))),
    ("m", 12, 8, ((-860, -1145, 303), (-790, -1214, 136), (-745, -1248, -40), (-725, -1247, -224), (-732, -1211, -418))),
    ("m", 12, 8, ((-773, -1311, 440), (-749, -1356, 219), (-665, -1388, 30), (-521, -1406, -124), (-315, -1411, -246))),
    ("m", 14, 8, ((-635, -1269, -383), (-670, -1198, -542), (-664, -1119, -688), (-618, -1030, -823), (-532, -933, -946))),
    ("m", 14, 8, ((-338, -1381, -383), (-416, -1344, -581), (-445, -1259, -754), (-426, -1127, -902), (-358, -948, -1024))),
    ("m", 15, 8, ((-108, -1465, -383), (-168, -1420, -584), (-184, -1337, -762), (-156, -1216, -917), (-84, -1056, -1050))),
    ("m", 13, 8, ((-9, -1405, -143), (70, -1493, -418), (19, -1375, -642), (-3, -1168, -820), (160, -988, -959))),
    ("m", 15, 8, ((188, -1425, -143), (183, -1451, -430), (198, -1335, -685), (270, -1142, -880), (435, -942, -985))),
    ("m", 12, 8, ((501, -1364, 97), (532, -1411, -150), (492, -1422, -363), (381, -1397, -541), (199, -1335, -685))),
    ("m", 13, 8, ((632, -1379, 131), (683, -1360, -144), (638, -1304, -412), (508, -1238, -648), (304, -1189, -828))),
    ("m", 14, 8, ((797, -1220, 131), (857, -1244, -190), (759, -1210, -489), (625, -1088, -750), (575, -845, -959))),
    ("m", 12, 8, ((945, -992, 28), (983, -994, -252), (877, -993, -545), (792, -898, -771), (896, -615, -855))),
    ("m", 12, 8, ((-972, -978, 103), (-950, -871, -195), (-904, -870, -518), (-783, -828, -783), (-536, -601, -913))),
    ("m", 13, 8, ((-751, -1154, -217), (-808, -1033, -389), (-815, -960, -601), (-746, -914, -801), (-574, -872, -934))),
    ("m", 13, 8, ((-818, -1012, -452), (-776, -1025, -622), (-716, -989, -760), (-639, -902, -868), (-543, -765, -946))),
    ("m", 13, 8, ((-691, -1244, -418), (-635, -1205, -609), (-545, -1153, -771), (-419, -1088, -905), (-258, -1010, -1011))),
    ("m", 13, 8, ((-309, -1427, -246), (-331, -1427, -461), (-325, -1375, -652), (-291, -1269, -818), (-229, -1110, -959))),
    ("m", 14, 8, ((903, -1092, 529), (914, -1033, 222), (959, -938, -78), (990, -783, -346), (957, -548, -557))),
    ("m", 15, 8, ((863, -1262, 267), (853, -1223, -73), (869, -1131, -417), (898, -927, -670), (928, -555, -737))),
    ("m", 12, 8, ((784, -1206, 110), (868, -1191, -127), (827, -1225, -370), (690, -1249, -580), (489, -1205, -719))),
    ("m", 12, 8, ((835, -1117, -452), (857, -979, -571), (830, -882, -690), (755, -826, -811), (630, -810, -932))),
    ("s", 3.6, 3.5, ((-56, 456, 1177), (-229, 344, 1456), (-258, 82, 1558), (-178, -233, 1561), (-26, -503, 1541))),
    ("s", 3, 3, ((-23, 455, 1232), (-179, 368, 1537), (-214, 120, 1639), (-150, -184, 1615), (-9, -440, 1537))),
    ("s", 3, 3, ((140, 363, 1306), (-94, 352, 1544), (-151, 129, 1644), (-100, -174, 1632), (-9, -422, 1533))),
    ("s", 5, 4.5, ((122, -169, 1418), (351, -428, 1577), (548, -715, 1388), (752, -908, 1070), (946, -906, 746), (1076, -623, 485))),
    ("s", 3.2, 3, ((106, -152, 1385), (384, -388, 1534), (601, -669, 1341), (778, -876, 975), (917, -843, 678), (1010, -379, 732))),
    ("s", 4, 3.5, ((180, 137, 1371), (418, 172, 1473), (635, 258, 1379), (800, 268, 1193), (885, 75, 1021))),
    ("s", 3.5, 3, ((163, 21, 1388), (247, 25, 1467), (315, 2, 1485), (367, -47, 1442), (402, -124, 1339))),
    ("s", 3.5, 3, ((-207, -313, 1507), (-308, -542, 1380), (-521, -906, 1135), (-766, -1101, 932), (-963, -826, 930))),
    ("s", 3.5, 3, ((-364, -463, 1503), (-228, -812, 1490), (-272, -1090, 1306), (-340, -1303, 1024), (-278, -1460, 714))),
    ("s", 3.2, 3, ((-863, -729, 1057), (-974, -982, 850), (-833, -1177, 690), (-592, -1369, 573), (-405, -1610, 495))),
    ("s", 4, 3.5, ((370, 724, 1223), (646, 542, 1255), (847, 340, 1115), (996, 156, 875), (1116, 28, 605))),
    ("s", 3.5, 3, ((735, 1065, 828), (979, 929, 560), (1129, 621, 440), (1245, 276, 327), (1389, 33, 80))),
    ("s", 3.5, 3, ((832, 676, 527), (1000, 650, 364), (1124, 371, 152), (1237, 115, 20), (1372, 154, 97))),
    ("s", 3.5, 3, ((-947, 320, 507), (-998, 97, 335), (-1184, -95, 142), (-1337, -206, -92), (-1292, -184, -383))),
    ("s", 3.5, 3, ((-955, 297, 480), (-1016, 153, 218), (-1147, -11, -20), (-1279, -232, -175), (-1342, -543, -189))),
    ("s", 3.5, 3, ((764, -829, 920), (1010, -876, 573), (1134, -779, 150), (1087, -565, -214), (820, -263, -383))),
)


# ---------------------------------------------------------------- the hair

EDGE = ([-180, -148, -122, -104, -92, -80, -66, -58, -48, -38, -24, -9, 2, 14, 32, 46, 58, 66, 80, 92, 104, 122, 148, 180],
        [-0.088, -0.084, -0.050, -0.006, 0.008, -0.026, -0.022, 0.004, 0.034, 0.057, 0.079, 0.0885, 0.0870, 0.081, 0.061, 0.038, 0.006, -0.022, -0.026, 0.008, -0.006, -0.050, -0.084, -0.088])
"""How high his hair starts at each turn round the head (degrees, 0 the nose, his right positive): highest at the parting."""


def turn_of(p: np.ndarray) -> np.ndarray:
    return np.degrees(np.arctan2(p[:, 0], p[:, 1] - CENTRE[1]))


def above(p: np.ndarray) -> np.ndarray:
    """How high over the hairline each point lies."""
    turn = turn_of(p)
    return p[:, 2] - np.interp(turn, *EDGE)


def bare(face: Face, p: np.ndarray) -> np.ndarray:
    """The skin the hair lies over: the head and the ears' upper halves."""
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], -1)
    return np.minimum(face.skull(p), sdf.ellipsoid(q, (0.0985, -0.0160, -0.0060), (0.0150, 0.0230, 0.0230)))


class Strand:
    """One lock along `path` (metres): a lens across, thin at its root and running out to a point."""

    def __init__(self, kind: str, wide: float, thick: float, path: np.ndarray, face: Face, long: int = 9) -> None:
        from scipy.interpolate import CubicSpline
        self.kind = kind
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        self.long = float(s[-1])
        self.t = t = np.linspace(0.0, 1.0, long + 1)
        at = CubicSpline(s, path)(t * s[-1])
        out = unit(at - CENTRE)
        sink = {"u": 0.0030, "m": 0.0, "a": -0.0022, "s": -0.0010}[kind]
        root = 1.0 - ease(t / 0.22)
        if kind != "s":
            at = at - out * (sink + 0.45 * thick + 1.5 * thick * root)[:, None]
            for _ in range(3):  # never into the skin, but for its root
                d = bare(face, at)
                least = 0.0035 - 0.006 * root + (0.0 if kind == "u" else 0.0025) * (1.0 - root)
                at = at + sdf.gradient(lambda q: bare(face, q), at) * np.maximum(least - d, 0.0)[:, None]
        else:
            at = at - out * (0.006 * root)[:, None]
        way = unit(np.gradient(at, axis=0))
        out = unit(at - CENTRE)
        out = unit(out - way * (out * way).sum(1)[:, None])
        self.at, self.way, self.out, self.side = at, way, out, np.cross(way, out)
        full = 0.46 if kind != "s" else 0.25
        up, down = ease(t / full), 1.0 - np.clip((t - full) / (1.0 - full), 0.0, 1.0) ** 1.9
        shape = np.where(t < full, 0.14 + 0.86 * up, 0.03 + 0.97 * down)
        self.wide, self.thick = wide * shape, thick * (0.25 + 0.75 * shape) * np.where(t > 0.999, 0.1, 1.0)

    ROUND = ((-1.0, -0.10), (-0.62, 0.36), (0.0, 0.62), (0.62, 0.36), (1.0, -0.10), (0.0, -0.42))
    """The lens: five points over it from edge to edge, and one under it."""
    THIN = ((-1.0, 0.0), (0.0, 0.70), (1.0, 0.0), (0.0, -0.55))

    def mesh(self, number: int) -> tuple:
        ring = self.THIN if self.kind == "s" else self.ROUND
        ring = np.array(ring + ring[:1])
        m, n = len(ring), len(self.at)
        a, b = ring[:, 0], ring[:, 1]
        points = self.at[:, None] + self.side[:, None] * (self.wide[:, None] * a)[..., None] + self.out[:, None] * (self.thick[:, None] * b)[..., None]
        faces = []
        for i in range(n - 1):
            for j in range(m - 1):
                p = i * m + j
                faces += [(p, p + m, p + 1), (p + 1, p + m, p + m + 1)]
        across = np.tile(np.array([-1.0, 0.0, 1.0, 1.3, 1.5] if m == 5 else [-1.0, -0.62, 0.0, 0.62, 1.0, 1.25, 1.5]), n)
        along = np.repeat(self.t, m)
        lie = np.array([-1.0, 0.0, 1.0, 1.1, 1.2] if m == 5 else [-1.0, -0.62, 0.0, 0.62, 1.0, 1.1, 1.2])
        uv = np.stack([(self.wide[:, None] * lie).ravel() * 1.12, along * self.long], -1)
        extra = {"across": across, "along": along, "lock": np.full(m * n, float(number)), "wide": np.repeat(self.wide, m), "long": np.full(m * n, self.long),
                 "side": np.repeat(self.side, m, 0), "way": np.repeat(self.way, m, 0), "kind": np.full(m * n, float("bumas".index(self.kind)))}
        return points.reshape(-1, 3), np.array(faces), uv, extra


def looked_at(points: np.ndarray, faces: np.ndarray, rays: int = 130) -> np.ndarray:
    """Which triangles can be seen from outside, asked at three places on each (folk_hair.seen asks at its middle alone)."""
    out = seen(points, faces, rays)
    for k in range(3):
        hidden = np.nonzero(~out)[0]
        q = points[faces]
        toward = q * 0.12 + q[:, k:k + 1] * 0.88
        # The whole hair stands in the way; only the small copies of the hidden ones are asked about.
        both = np.concatenate([points, toward[hidden].reshape(-1, 3) + unit(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]))[hidden].repeat(3, 0) * 0.0003])
        extra = np.arange(len(hidden) * 3).reshape(-1, 3) + len(points)
        out[hidden] |= seen(both, np.concatenate([faces, extra]), rays)[len(faces):]
    return out


class Strands:
    """His head of hair, as build_folk.py wants one."""
    short, beard, tied = False, False, False

    def __init__(self, face: Face) -> None:
        self.face, self.locks, self.tails = face, [], {}
        self.line = dict(front=0.1050, temple=0.0640, burn=-0.010, nape=-0.080)
        for kind, wide, thick, path in LOCKS:
            self.locks.append(Strand(kind, wide * 1e-3, thick * 1e-3, np.array(path, dtype=float) * 1e-4, face, {"u": 8, "m": 10, "a": 9, "s": 12}[kind]))

        spots = np.concatenate([k.at[1:-2] for k in self.locks if k.kind != "s"]) - CENTRE
        self.far, self.to = np.linalg.norm(spots, axis=1), unit(spots)
        for k in self.locks:  # every lock grows out of the under-hair, none lies on it with a cut end
            if k.kind != "s":
                r = np.linalg.norm(k.at - CENTRE, axis=1)
                w = unit(k.at - CENTRE)
                least = np.minimum(r, self.hull(w) - 0.9 * k.thick - 0.001)
                k.at = CENTRE + w * (r + (least - r) * (1.0 - ease((k.t - 0.04) / 0.24)))[:, None]

    def hull(self, way: np.ndarray) -> np.ndarray:
        """How far from the middle the under-hair lies each way: a little inside the locks there."""
        near = np.exp((way @ self.to.T - 1.0) / 0.012) + 1e-12
        return (near * self.far).sum(1) / near.sum(1) - 0.0022

    def cap(self, p: np.ndarray) -> np.ndarray:
        """Below -0.004 where the scalp is never seen."""
        return self.face.skull(p) - 0.0150 * ease((above(p) - 0.004) / 0.016) + 0.004

    def under(self, turns: int = 44, rows: int = 9) -> tuple:
        """The under-hair: a dark shell a little inside the locks, tucked into the skin at the hairline."""
        a = np.radians(np.linspace(-180.0, 180.0, turns + 1))
        ups = np.radians(np.linspace(-78.0, 90.0, 169))
        A, B = np.meshgrid(a, ups, indexing="ij")
        way = np.stack([np.sin(A) * np.cos(B), np.cos(A) * np.cos(B), np.sin(B)], -1)
        on = sdf.march(self.face.skull, CENTRE + way.reshape(-1, 3) * 0.2, -way.reshape(-1, 3), 0.199).reshape(way.shape)
        points, extra = [], []
        for i in range(turns + 1):
            start = np.nonzero(above(on[i]) > 0.0)[0][0]
            v = np.linspace(0.0, 1.0, rows) ** 1.15
            k = start + v * (len(ups) - 1 - start)
            lo = np.minimum(k.astype(int), len(ups) - 2)
            f = (k - lo)[:, None]
            skin = on[i, lo] * (1 - f) + on[i, lo + 1] * f - CENTRE
            w = unit(skin)
            r = np.linalg.norm(skin, axis=1)
            hull = self.hull(w)
            grown = ease(np.arange(rows) / 2.0)
            r = np.where(np.arange(rows) == 0, r - 0.003, np.maximum(r + 0.0025, r * (1 - grown) + np.maximum(hull, r + 0.003) * grown))
            points.append(CENTRE + w * r[:, None])
            extra.append(v)
        points = np.array(points)
        points[:, -1] = points[:, -1].mean(0)
        faces = []
        for i in range(turns):
            for j in range(rows - 1):
                p = i * rows + j
                faces += [(p, p + 1, p + rows + 1), (p, p + rows + 1, p + rows)]
        n = (turns + 1) * rows
        p = points.reshape(-1, 3)
        turn = np.repeat(a, rows)
        uv = np.stack([turn * 0.115, np.tile(np.linspace(0, 1, rows), turns + 1) * 0.17], -1)
        way = np.gradient(points, axis=1).reshape(-1, 3)
        way = unit(way + 1e-9)
        ex = {"across": turn / 0.13, "along": np.tile(np.linspace(0, 1, rows), turns + 1), "lock": np.zeros(n), "wide": np.full(n, 0.0150), "long": np.full(n, 0.17), "side": unit(np.cross(way, unit(p - CENTRE)) + 1e-9), "way": way, "kind": np.zeros(n)}
        return p, np.array(faces), uv, ex

    def build(self, triangles: int) -> Piece:
        parts = [self.under()] + [k.mesh(i + 1) for i, k in enumerate(self.locks)]
        points, faces, uvs, extra, normals, base = [], [], [], {}, [], 0
        for (p, f, uv, ex), m in zip(parts, [0] + [5 if k.kind == "s" else 7 for k in self.locks]):  # m: how many points a ring has
            q = p[f]
            if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(1) - (CENTRE if base == 0 else p.reshape(-1, m, 3).mean(1)[f[:, 0] // m]))).sum() < 0.0:
                f = f[:, ::-1]
            if base == 0:
                n = smooth_normals(p, f)
                n = unit(n + unit(p - CENTRE))
            else:  # the seam under it: both its points turn alike
                n = smooth_normals(p, f).reshape(-1, m, 3)
                n[:, 0] = n[:, -1] = n[:, 0] + n[:, -1]
                n = unit(n.reshape(-1, 3))
            points.append(p), uvs.append(uv), faces.append(f + base), normals.append(n)
            for k, v in ex.items():
                extra.setdefault(k, []).append(v)
            base += len(p)
        points, faces, uvs, normals = (np.concatenate(v) for v in (points, faces, uvs, normals))
        extra = {k: np.concatenate(v) for k, v in extra.items()}
        # What is buried in the head or under other locks goes.
        inside = self.face.skull(points) < -0.0020
        faces = faces[~inside[faces].all(1)]
        faces = faces[(faces[:, 0] < len(parts[0][0])) | (extra["kind"][faces[:, 0]] > 3.5) | looked_at(points, faces)]
        faces = whole(points, faces, 14)  # nor crumbs of locks that hardly show
        used = np.unique(faces)
        new = np.full(len(points), -1)
        new[used] = np.arange(len(used))
        ball = unit(points - CENTRE)
        piece = Piece("hair", points[used], new[faces], unit(normals * 0.62 + ball * 0.38)[used], "hair", None, 1.25, "strands")
        piece.uv = uvs[used]
        shell = faces[faces[:, 0] < len(parts[0][0])]  # single locks would throw stripes on his brow: the under-hair throws the shadow
        have = np.unique(shell)
        piece.thrower = (new[have], np.searchsorted(have, shell))
        piece.extra = {k: v[used] for k, v in extra.items()}
        print("FOLK hair: %d locks, %d triangles" % (len(self.locks), len(piece.faces)))
        return piece


# ---------------------------------------------------------------- the beard

def whiskers(face: Face, p: np.ndarray) -> np.ndarray:
    """How thick his beard grows at each place on the face (0 to 1): full on the chin, thin up the jaw, a tuft under the lip, a moustache
    that is darkest at the mouth's corners."""
    x, z = np.abs(p[:, 0]), p[:, 2]
    turn = np.abs(turn_of(p))
    m, w = face.mouth_at, face.mouth_wide
    line = m + face.smile * (x / w) ** 2
    soft = lambda a, b, v: ease((v - a) / (b - a))
    front = (p[:, 1] > 0.0) * soft(0.054, 0.070, np.hypot(x, p[:, 1] + 0.012))  # not on the throat
    # The jaw: from the chin to before the ears.
    top = np.interp(turn, [0, 12, 22, 32, 44, 56, 68, 78], [m - 0.0240, m - 0.0230, m - 0.0180, m - 0.0050, -0.0580, -0.0440, -0.0290, -0.0170])
    deep = np.interp(turn, [0, 22, 34, 50, 78], [0.0100, 0.0120, 0.0250, 0.0440, 0.0420])
    most = np.interp(turn, [0, 26, 40, 56, 66, 84], [1.0, 1.0, 0.80, 0.62, 0.44, 0.0])
    jaw = most * soft(0.0, 1.0, (top - z) / deep) ** 0.8
    # The moustache, its ends turned down.
    u = x / w
    middle = line + np.interp(u, [0, 0.12, 0.5, 0.9, 1.2, 1.4], [0.0112, 0.0104, 0.0100, 0.0070, 0.0008, -0.0040])
    half = np.interp(u, [0, 0.5, 0.9, 1.15, 1.4], [0.0026, 0.0034, 0.0046, 0.0056, 0.0030])
    lip = np.interp(u, [0, 0.10, 0.35, 0.8, 1.0, 1.18, 1.36], [0.40, 0.50, 0.62, 0.84, 1.0, 0.86, 0.0]) * np.exp(-np.abs((z - middle) / half) ** 2.4)
    tuft = 0.80 * np.exp(-np.abs(x / np.interp(z, [m - 0.027, m - 0.013], [0.0022, 0.0066])) ** 2.0) * soft(m - 0.0300, m - 0.0220, z) * soft(m - 0.0115, m - 0.0160, z)
    return np.maximum.reduce([jaw, lip, tuft]) * front * soft(-0.1470, -0.1390, z)


def tufts(face: Face, count: int = 84, seed: int = 7) -> Piece:
    """Short hairs that stand out of the painted beard: along the jaw's edge, on the chin, at the moustache's ends."""
    dice = np.random.default_rng(seed)
    turn, up = np.radians(dice.uniform(-40, 40, 9000)), np.radians(dice.uniform(-70, -30, 9000))
    way = np.stack([np.sin(turn) * np.cos(up), np.cos(turn) * np.cos(up), np.sin(up)], -1)
    at = sdf.march(face.field, CENTRE + way * 0.25, -way, 0.249)
    much = whiskers(face, at)
    low = ease((face.mouth_at - 0.022 - at[:, 2]) / 0.020)
    lip = (at[:, 2] > face.mouth_at - 0.004) & (np.abs(at[:, 0]) > 0.30 * face.mouth_wide) & (np.abs(at[:, 0]) < 1.25 * face.mouth_wide)
    # Those on the chin's edge start high enough to end on the beard, or they would hang under it like single teeth.
    keep = (dice.random(9000) < low * ease((much - 0.72) / 0.20)) & (at[:, 2] > -0.1290)
    at, lip = at[keep], lip[keep]
    chosen = []
    for i in range(len(at)):  # none on top of another
        if all(np.linalg.norm(at[i] - at[j]) > (0.0052 if lip[i] else 0.0066) for j in chosen):
            chosen.append(i)
        if len(chosen) == count:
            break
    at, lip = at[chosen], lip[chosen]
    n = sdf.gradient(face.field, at)
    # None under the jaw beside the chin: they would hang free there.
    good = lip | (np.abs(turn_of(at)) < 14.0) | (n[:, 2] > -0.38)
    at, lip, n = at[good], lip[good], n[good]
    points, faces, extra = [], [], []
    for i, (p, out, up_) in enumerate(zip(at, n, lip)):
        side = np.sign(p[0]) * min(abs(p[0]) / 0.02, 1.0)
        run = vec(0.75 * side, 0.0, -0.55) if up_ else vec(0.10 * side, 0.12, -1.0)
        run = unit((run - out * (run @ out) + out * (0.16 if up_ else 0.14) + vec(*dice.normal(0, 0.12, 3)))[None])[0]
        long = dice.uniform(0.0050, 0.0068) if up_ else dice.uniform(0.0062, 0.0098)
        wide = dice.uniform(0.0011, 0.0015) if up_ else dice.uniform(0.0014, 0.0021)
        if not up_:  # shorter and finer towards the beard's ends, or they would lie loose on the stubble
            ends = 1.0 - 0.45 * float(ease((abs(math.degrees(math.atan2(p[0], p[1] + 0.012))) - 18.0) / 20.0))
            long, wide = long * ends, wide * ends
        across = unit(np.cross(run, out)[None])[0]
        base = len(points)
        foot = p - run * long * 0.15 - out * 0.0007
        for t, k in ((0.0, 0.8), (0.5, 1.0)):
            c = foot + run * long * t + out * 0.0009 * math.sin(t * math.pi)
            points += [c - across * wide * k, c + out * wide * 0.75 * k, c + across * wide * k]
            extra += [t] * 3
        points.append(foot + run * long)
        extra.append(1.0)
        for j in range(2):
            faces += [(base + j, base + j + 3, base + j + 1), (base + j + 1, base + j + 3, base + j + 4), (base + 3 + j, base + 6, base + 4 + j)]
        faces += [(base + 5, base + 6, base + 3)]
    points, faces = np.array(points), np.array(faces)
    q = points[faces]
    turned = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(1) - points[(faces[:, 0] // 7) * 7 + 3] * 0.5 - points[(faces[:, 0] // 7) * 7 + 5] * 0.5)).sum(1) < 0.0
    faces[turned] = faces[turned][:, ::-1]
    egg = unit(np.repeat(n, 7, 0))
    piece = Piece("beard", points, faces, unit(egg + 0.4 * smooth_normals(points, faces)), "brow", None, 1.0, "whisker")
    piece.uv = np.stack([np.tile([0.0, 0.0015, 0.003, 0.0, 0.0015, 0.003, 0.0015], len(at)), np.tile([0, 0, 0, 0.004, 0.004, 0.004, 0.008], len(at))], -1)
    piece.extra["along"] = np.array(extra)
    lower = np.repeat((at[:, 2] < face.mouth_at - 0.004).astype(float), 7)
    piece.shapes = {"talk": heads.jaw(points, face, lower), "smile": heads.smiled(points, face)}
    return piece


# ---------------------------------------------------------------- the glasses

def square_glasses(face: Face, at: float = 0.0448, down: float = 0.0034, y: float = 0.1190) -> list:
    """Heavy black glasses with nothing written on them, cut from one flat plate: a brow bar that lifts a little to its outer corners, glasses
    wider above than below, broad flat arms. at, down: a glass's middle; y: how far forward they sit."""
    from scipy.interpolate import CubicSpline
    n = 32
    ez = face.eye[1] - down

    def line(spots: list) -> np.ndarray:  # a closed soft line through these places (tenths of a millimetre from the glass's middle)
        q = np.array(spots + spots[:1], dtype=float) * 1e-4
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1) ** 0.6)])
        fine = CubicSpline(s, q, bc_type="periodic")(np.linspace(0, s[-1], 401))
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
        k = np.linspace(0, s[-1], n, endpoint=False)
        return np.stack([np.interp(k, s, fine[:, i]) for i in range(2)], -1) + vec(at, ez)
    inner = line([(-289, 120), (-262, 196), (-180, 222), (0, 232), (190, 238), (286, 212), (312, 130), (286, -60), (232, -190), (110, -238), (-60, -236), (-190, -190), (-262, -60)])
    outer = line([(-340, 130), (-322, 246), (-200, 288), (0, 304), (220, 318), (386, 310), (424, 206), (372, -50), (296, -236), (130, -290), (-70, -288), (-232, -242), (-318, -70)])
    bend = lambda x: y - 0.0115 * np.clip(np.abs(x) / 0.088, 0, 1.2) ** 2.2
    ring = lambda q, back: np.stack([q[:, 0], bend(q[:, 0]) - back, q[:, 1]], -1)
    front = vec(0, 1.0, 0)
    out_ = []

    def strip(name: str, rows: list, look, closed: bool, edge: tuple) -> Piece:
        """Rows of points (from one side of a face of the plate to the other), all turned to `look`: every face of its own, so its edge stays sharp."""
        rows = np.array(rows)
        m, k = rows.shape[:2]
        faces = []
        for j in range(m - 1):
            for i in range(k if closed else k - 1):
                p, q = j * k + i, j * k + (i + 1) % k
                faces += [(p, p + k, q + k), (p, q + k, q)]
        look = np.broadcast_to(look, rows.shape).reshape(-1, 3)
        points, faces = rows.reshape(-1, 3), np.array(faces)
        t = points[faces]
        if (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * look[faces[:, 0]]).sum() < 0:
            faces = faces[:, ::-1]
        piece = Piece(name, points, faces, unit(look), "fixed", None, 1.7, "acetate")
        piece.extra["edge"] = np.repeat(np.array(edge, dtype=float), k)
        return piece
    way = np.roll(outer, -1, 0) - np.roll(outer, 1, 0)
    away = unit(np.stack([way[:, 1], 0 * way[:, 0], -way[:, 0]], -1))
    if (away[:, [0, 2]] * (outer - outer.mean(0))).sum() < 0:
        away = -away
    small = lambda q, k, mid: q + (mid - q) * k
    bevel_o, bevel_i = small(outer, 0.16, inner), small(inner, 0.12, outer)
    rim = [strip("glasses.R", [ring(outer, 0.0064), ring(outer, 0.0012)], away, True, (0.6, 0.8)),
           strip("glasses.R", [ring(outer, 0.0012), ring(bevel_o, 0.0)], away * 0.8 + front, True, (1.0, 1.0)),
           strip("glasses.R", [ring(bevel_o, 0.0), ring(bevel_i, 0.0)], front, True, (0.35, 0.2)),
           strip("glasses.R", [ring(bevel_i, 0.0), ring(inner, 0.0064)], -away + front * 0.5, True, (0.0, 0.0)),
           strip("glasses.R", [ring(outer, 0.0064), ring(inner, 0.0064)], -front, True, (0.0, 0.0))]
    # The bridge: the same plate, from one glass to the other over the nose.
    side = outer[outer[:, 0] < at - 0.0300]
    top, x0 = side[:, 1].max() - 0.0012, side[side[:, 1].argmax()][0] + 0.0012
    xs = np.linspace(-x0, x0, 9)
    arch = 1.0 - (xs / x0) ** 2
    high, low = top - 0.0020 * arch, ez + 0.0045 + 0.0080 * arch ** 0.7
    at_ = lambda z, back: np.stack([xs, bend(xs) + 0.0002 - back, z], -1)
    up = vec(0, 0, 1.0)
    rim += [strip("glasses", [at_(high, 0.0064), at_(high, 0.0012)], up, False, (0.6, 0.8)), strip("glasses", [at_(high, 0.0012), at_(high - 0.0011, 0.0)], up + front, False, (1.0, 1.0)),
            strip("glasses", [at_(high - 0.0011, 0.0), at_(low, 0.0)], front, False, (0.35, 0.2)), strip("glasses", [at_(low, 0.0), at_(low, 0.0064)], -up, False, (0.0, 0.0))]
    # The arms: from the upper corners back over the ears, broad as a finger.
    x = float(outer[:, 0].max())
    path = np.array([vec(x - 0.0030, bend(x) - 0.0020, ez + 0.0212), vec(x + 0.0012, bend(x) - 0.0130, ez + 0.0208), vec(0.1040, 0.058, ez + 0.0190), vec(0.1090, 0.020, ez + 0.0170), vec(0.1100, -0.018, ez + 0.0110)])
    tall = np.array([0.0076, 0.0074, 0.0062, 0.0052, 0.0040])
    h = lambda k, dx: path + np.stack([np.full(5, dx), 0 * tall, tall * k], -1)
    right = vec(1.0, 0.1, 0)
    rim += [strip("glasses.R", [h(1.0, -0.0014), h(1.0, 0.0012)], up, False, (0.8, 1.0)), strip("glasses.R", [h(1.0, 0.0012), h(0.80, 0.0024)], up + right, False, (1.0, 0.9)),
            strip("glasses.R", [h(0.80, 0.0024), h(-0.80, 0.0024)], right, False, (0.35, 0.2)), strip("glasses.R", [h(-0.80, 0.0024), h(-1.0, -0.0014)], right - up, False, (0.0, 0.0)),
            strip("glasses.R", [h(1.0, -0.0014), h(-1.0, -0.0014)], -right, False, (0.1, 0.0))]
    for piece in rim:
        out_ += [piece] if piece.name == "glasses" else [piece, piece.mirrored("glasses.L")]
    return out_


def worn(face: Face) -> list:
    return square_glasses(face) + [tufts(face)]
