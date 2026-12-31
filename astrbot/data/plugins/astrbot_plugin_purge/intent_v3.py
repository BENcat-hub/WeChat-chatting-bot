# -*- coding: utf-8 -*-
"""更多说明见学习包 README。"""

from __future__ import annotations

import re

try:  
    from .scene_v2 import CLOTHES, WARDROBE_ACT
except Exception:  # noqa: BLE001
    try:
        from scene_v2 import CLOTHES, WARDROBE_ACT  # type: ignore
    except Exception:  # noqa: BLE001
        CLOTHES = re.compile(r"(旗袍|裙子|衬衫|外套|睡衣|内衣|丝袜|黑丝|高跟|鞋|套装|校服|泳装)")
        WARDROBE_ACT = re.compile(r"(穿上|换上|换回|脱掉|脱了|换上|套上|拿来|递给我|穿上吧)")



DAILY = "daily"
FLIRT = "flirt"
EXPLICIT = "explicit"

I_DAILY = "daily_task"
I_TALK = "daily_talk"
I_MEMORY = "memory_intimate"
I_TEASE = "tease"
I_EXPLICIT = "explicit"
I_POSE = "pose_change"
I_META = "meta"
I_WARDROBE = "wardrobe"
I_PIC = "request_pic"          

ALL_INTENTS = (
    I_DAILY, I_TALK, I_MEMORY, I_TEASE, I_EXPLICIT, I_POSE, I_META, I_WARDROBE, I_PIC,
)

ROLEPLAY_INTENTS = frozenset({I_MEMORY, I_TEASE, I_EXPLICIT, I_POSE})




META = re.compile(
    r"(写(一|个|段|篇|章)|小说|正文|情节|剧本|故事|字数|扩写|续写|润色|"
    r"帮我(写|查|搜|翻|翻译|算|整理|总结|设|改|做|读|生成|截)|"r"帮忙(写|查|弄|看)|替我(写|查|问)|"r"查一下|搜一下|搜索|打开|运行|执行|安装|下载|发我|扮演|"
    r"改一下|改成|写个|截图|定时|提醒我|记一下|翻译|总结|报错|命令|脚本|"
    r"文件|表格|邮件|会议|日程|设定|人设|你是(谁|什么))"
)

INTIMATE_THING = re.compile(
    r"(姿势|那晚|那次|床上|身体|弄我|要我|做的时候|舒服|爽|射|湿|硬|叫出来|"
    r"腿软|腰酸|嗓子|内衣|没穿)"
)
MEMORY_ASK = re.compile(
    r"((你)?(还)?记得[^。！？\n]{0,12}(吗|么|呢|不)|上次(我们|咱们)|我们(上次|以前)|"
    r"以前(我们|咱们)|第一次(见面|见面)|我们怎么认识)"
)

DAILY_TASK = re.compile(
    r"(倒(一?杯|点|瓶)?水|倒水|接水|端水|拿水|递水|喝(一)?口水|喝水|"
    r"我(先去|去|得去|要去|该去)(倒|拿|端|接|洗|做|收|买|取|扔|关|开|换|上|睡)|"
    r"吃饭|吃点东西|盛饭|洗碗|做饭|煮[^。！？\n]{0,3}面|点外卖|买菜|"
    r"洗个?澡|冲个?澡|泡澡|换(个|件|身)?衣服|收拾|打扫|开门|关门|"
    r"拿快递|取快递|上个厕所|去趟|出去一下|先忙|忙完|"
    r"接个?电话|打个?电话|回个?(电话|消息|微信)|发个?消息|"
    r"回公司|出差|去医院|看医生|拿药|买药|"
    r"出门|上班|下班|上课|下课|开会|加班|回(家|来|去)|到了|在路上|堵车|"
    r"刷牙|洗脸|起床|睡了|中午|晚上|几点了|等我[^。！？\n]{0,5}(分钟|一下|会|会儿)|"
    r"(?:今天|明天|后天|昨天|周[一二三四五六日天]|星期[一二三四五六日天])"
    r"[^。！？\n]{0,6}(?:去|来|有|要|上|下|回|见|约|忙|开|放|休)|"
    r"(?:在|到|进)门口了?|(?:门|窗|窗户|空调|灯|水龙头|煤气)[^。！？\n]{0,4}(?:没关|没锁|忘了关|开着)|"
    r"天气|下雨|下雪|好吃|好喝|咸|淡|甜|辣)"
)

DAILY_CARE = re.compile(
    r"(躺(床|沙发)?上?(休息|睡)?|去床上躺|上床睡|早点睡|多喝(点)?水|注意身体|别累着|好好休息|"
    r"你去(歇|睡|躺)|你先(歇|睡))"
)

STOP = re.compile(
    r"(今天(就)?不了|今天不(做|要|来|行)|不做了|不要了|够了|停下|停一下|先停|"
    r"歇一会|歇一下|休息吧|太累|累坏|累了|不想了|不想做|到此为止|睡觉吧|不来了|"
    r"改天(吧|再)|下次(吧|再)|别碰(我)?|别动(我)?|放开我|松手|不要继续|别继续)"
)


MEMORY_CUE = re.compile(
    r"(昨晚|昨儿|昨天|上次|刚才|刚刚|那晚|那一次|前天|今早|今天早上|午睡|"
    r"梦里|上回|前几天|以前|之前|昨晚你|昨晚我)"
)

INTIMACY_MEM = re.compile(
    r"(辛苦|累坏|累着|累成|没睡好|没睡够|腿软|腰酸|嗓子哑|声音都|"
    r"要了我|弄了|弄得|弄我|弄到|折腾到|折腾|做了几次|多少次|忍了多久|憋了多久|"
    r"舒服死|太舒服|爽死|去了几次|射了|弄疼|太用力|"
    r"那晚的事|那件事|床上的事|上次你|昨晚你[^。！？\n]{0,6}(弄|要|做|折腾|那么|这么)|"
    r"走路还(酸|软|疼)|腰还|腿还|还(软|酸)着|叫得|声音都哑)"
)
AFTER_SEX_CUE = re.compile(
    r"(走路还(是)?(酸|软|疼)|腰还(是)?(酸|软|疼)|腿还(是)?(软|酸|发抖)|还(软|酸)着|"
    r"站不稳|坐不下去|嗓子(都)?哑|叫得|声音都哑|"
    r"弄(那么|这么)晚|弄到几点|折腾到几点)"
)


SEX_ACT = re.compile(
    r"(做爱|爱爱|性爱|要我|睡你|(?<!早)上你|干你|操你|"
    r"插进|插进来|插到底|顶进|顶到底|抽送|抽插|进出|"
    r"射精|射在|射进|射满|内射|灌满|"
    r"口交|口活|舔我|含住|含着|深喉|咽下去|"
    r"阴[茎道蒂唇]|肉棒|鸡巴|龟头|小穴|穴口|乳头|奶头|后庭|肛门|屁眼|后穴|"
    r"高潮|泄了|勃起|好紧|塞满|填满|磨得|撑着|发烫|精液|白浊|吞下|咽下|"
    r"硬得|湿得|射了|舔|吮|插|顶到)"
)
SEX_STRONG = re.compile(
    r"(精液|白浊|肉棒|鸡巴|龟头|小穴|阴[茎道蒂唇]|乳头|奶头|后庭|肛门|屁眼|"
    r"射精|射在|射进|内射|灌满|插进|插到底|顶进|抽送|抽插|进出|口交|深喉|舔我|"
    r"操你|干你|做爱|爱爱|性爱|高潮|勃起|进去)"
)




COMPARE_FRAME = re.compile(
    r"(你更|比你|还是你|不如你|没你|比你嫩|谁更|比较起来|比起来|"
    r"图里|照片里|画里|本子|同人|漫画|动漫里|角色|那个女人|别的女人)"
)
SEX_ACTION_NOW = re.compile(
    r"(插|顶|抽|舔|含|吮|吸|摸你|揉|捏|脱|掀|撩|撕|做爱|性爱|要我|要你|"
    r"操你|干你|(?<!早)上你|进你|射|内射|湿了|硬了|夹|蹭|磨|亲你|吻你|抱你|压你)"
)

SEX_REACT = re.compile(
    r"(不行了|受不了|要到了|去了|爽死|太深|轻点|重点|快点|慢点|别停|继续|还要|"
    r"好硬|好湿|硬了|湿了|好紧)"
)

CLOTHING_ONLY = re.compile(r"(丝袜|黑丝|白丝|内裤|胸罩|吊带|蕾丝|情趣内衣|内衣|睡衣|旗袍)")
UNDRESS = re.compile(r"(脱|褪|解|掀|撩|扯|撕)")
ERRAND = re.compile(r"(拿条|拿个|拿一下|拿过来|拿过去|拿给我|递过来|递给我|递一下|洗一下|洗个|买|扔|收拾|充电|找一下|关一下|开一下|擦一下|扫一下|晾|端|收拾)")
PROPOSAL = re.compile(r"(要不要|想不想|要不要我|让我|我来|试试|想试|舍得|敢不敢)")

LIFELONG = re.compile(
    r"(嫁给我|娶你|娶我|结婚|当我的(?:妻子|老婆|女人)|做我(?:老婆|妻子)|"
    r"一辈子|余生|白头|以后我们|将来我们)"
)
COMPLIMENT = re.compile(r"(夸我|脸红|好香|好看|漂亮|可爱|迷人|勾人|好看吧|忍得住)")
TENSION = re.compile(r"(有点紧张|好紧张|害羞|不好意思|心跳|不敢看|脸热|腿软|手抖)")
NEG_CMD = re.compile(r"(别躲|别动|别停|别看|别夹|别咬|别忍|别憋|不许躲|不要躲)")
CLIMAX = re.compile(r"(快到了|要到了|我要来了|来了来了|憋不住|忍不住了|快来了|要去了)")

BODY_INVITE = re.compile(
    r"(垫(一)?(垫)?脚|踮(一)?(踮)?脚|抬(起)?(头|脸)|仰(起)?(头|脸)|低(下)?头|闭(上)?眼|"
    r"张(开)?嘴|伸出?手|过(来|去)点?|靠近(点|些)|看(着)?我|别躲|转(个|过)身)"
)
META_MORE = re.compile(r"(重写|改写|别用那么多|不要那么多(比喻|形容)|少点(修辞|描写)|"
                        r"别演|先别演|出戏|问你个(事|问题)|说正事)")

PHOTO_SEND_REQUEST = re.compile(
    r"(?:请|麻烦)?(?:你)?拍(?:一)?张(?:照片|照|自拍)?[，,\s]*(?:发给我|发我)(?:看看)?[吧呀啊。！？!?～~\s]*"
)
PIC_SEND = re.compile(r"(拍|照|图|片)[^。！？\n]{0,4}(发|给)(我|过来)")
PIC_LOOK = re.compile(r"(看看|瞧一瞧|拍一张|拍张|拍一个)[^。！？\n]{0,6}(现在的?样子|样子|你|身|脸)")
CLOTHING_ACT = re.compile(r"(穿|换|脱|套|披|系|解|拿|递|挂|叠|洗|买|取|掏|翻)")
WARDROBE_TAKE = re.compile(r"(拿出来|取出来|递给我|递过来|换上|给我拿|翻出来)")
WARDROBE_FIT = re.compile(r"(有点紧|太紧|松了|合身|不合适|显瘦|显胖|衬我|衬你)")

POSE = re.compile(
    r"(翻(个|过|身)|转(个|过)(身|来)|背过去|趴(好|下|着)|跪(好|下|起来)|"
    r"躺(下|好|平|着)|坐(起来|上来|下去|好)|站(起来|好|直)|"
    r"跨(上来|过去|坐)|爬(上来|过去|到)|"
    r"换个?(姿势|位置|地方)|换到|去(床上|沙发上|浴室|窗边|桌上)|"
    r"把腿[^。！？\n]{0,6}(抬|张|分|架|并)|张开腿|分开腿|腿(再)?张|"
    r"撅起来|翘起来|抬高点|压低点|自己动|你(自)?己动|上来|下去|转过去)"
)




SEX_ORDER = re.compile(
    r"(坐上来|坐上去|骑上来|骑上去|跨上来|跨坐上来|"
    r"把[^。！？\n]{0,8}(裙子?|衣服|上衣|裤子|内衣|内裤|胸罩|吊带|睡衣)"
    r"[^。！？\n]{0,6}(撩|掀|脱|扯|拉|推|褪|解|卷)|"
    r"撩起|掀起|掀开|把腿[^。！？\n]{0,6}(张|分|抬|架)|"
    r"张开腿|分开腿|撅起来|趴好|跪好|含住|舔一舔|舔舔|"
    r"自己动|动一动|插进来|顶进来|别停|"
    r"用下面[^。！？\n]{0,8}(蹭|磨|贴|顶)|用穴[^。！？\n]{0,8}(蹭|磨|夹)|"
    r"蹭我|磨我|顶我|夹我|贴着我[^。！？\n]{0,6}(蹭|磨)|"
    r"背对着我[^。！？\n]{0,12}(蹭|磨|贴|撅))"
)

TEASE = re.compile(
    r"(不让[你我]?(看|摸|碰)|不给[你我]?(看|摸|碰|亲)|给不给我|想不想|要不要|忍得住|"
    r"这么好看|真好看|好可爱|好漂亮|真漂亮|好乖|真乖|"
    r"怎么这么|是不是(想|要|被)|"
    r"看我(怎么|待会)|等我(怎么)|待会(再)?收拾|"
    r"求我|叫(我)?(一声|哥哥|名字)|叫出来|"
    r"别(忍着|憋着|躲)|忍(着|不住)|"
    r"偷偷|悄悄|瞄|盯着|看够|摸够|"
    r"亲一下|亲亲|再亲|抱一下|抱抱|再抱|抱一会|抱会儿|摸一下|蹭一下|"
    r"在等我|等我呢|还没睡|不睡|"
    r"还想要|想不想要|要不要我|想要我|睡前|睡之前|睡觉之前|"
    r"想你|想我|想不想我)"
)

BODY_MOVE = re.compile(
    r"(摸|揉|捏|掐|拍|蹭|磨|顶|插入|插进|进去|进出|抽出|拔出|抽送|"
    r"含|舔|吸|吮|咬|亲|吻|抱|搂|压|按|"
    r"抬|分|掰|脱|解|褪|撩|掀|夹|握|撸|套弄|动|摇|扭|挺|迎|"
    r"骑|坐|趴|跪|躺|翻|转|爬|缠|勾|贴|碰|探|伸|灌|"
    r"湿|硬|涨|抖|缩)"
)

COMPLAIN = re.compile(r"(这么晚|才回来|几点了|说好的|你忘了|忘了(吗|吧)|不算数|答应过)")
JEALOUS = re.compile(r"(刚才那个|那个女生|那个女人|谁啊|是谁|哪个女生|跟谁)")
BODY_COLD = re.compile(r"(手|身上|指尖)[^。！？\n]{0,4}(这么|怎么|好)?(凉|冰)")
CARE_GENTLE = re.compile(r"(别起来|不用起来|再躺|多躺|躺着别动|你歇着|别动我去)")
PRAISE_BODY = re.compile(
    r"(腰(这么|好|真|很)细|你(的)?(皮肤|手|腿|锁骨|肩膀)真|"
    r"你?身上[^。！？\n]{0,6}(味道|好香|香)|你(好香|好闻)|"
    r"眼睛[^。！？\n]{0,6}(勾|勾人|好看)|这双眼睛)"
)
OWE = re.compile(r"(欠我|还没还|该还了|补偿我|上次[^。！？\n]{0,6}(没|欠|答应))")
STAY = re.compile(r"(今晚)?(别|不要)(回去|走了)|留下来|住(下)?来|今晚住这")
HALF_NO = re.compile(r"(不行|不要|别)[^。！？\n]{0,3}(…|\.\.\.)")
TEASE_WHY = re.compile(r"(你|您)[^。！？\n]{0,4}(咬|掐|捏|拍|打|挠)我[^。！？\n]{0,3}(干嘛|干什么|做什么|呢)")
ASK_WHY = re.compile(r"(干嘛|干什么|做什么|怎么了|干嘛呢)")
PRAISE_CLOTHES = re.compile(r"(这身|衣服|裙子|旗袍|睡裙|裤子|衬衫)[^。！？\n]{0,6}(好看|漂亮|衬你|显|不错)")
AFFECTION = re.compile(r"(爱我|说爱我|喜欢你|想你了|想我|抱抱|亲亲|叫我名字)")



CONTINUE = re.compile(
    r"(继续|再来|接着|没完|不够|还要(?=$|[^\w]|一次|一回|嘛|吗|吧|呢|的|更多|再))"
)
INVITE = re.compile(
    r"(过来[^。！？\n]{0,6}(坐|躺|趴|抱|亲|靠|跪)|坐我(腿|怀)上|躺(我|到)(腿|怀|床)上|"
    r"(亲|抱|摸|搂)(我|一下我)|让我(亲|抱|摸)|把(我)?(抱|搂)(紧|住)|"
    r"(撩|掀|拉)(起来|开|下)|脱(了|掉)?(吧|它|下来)|"
    r"睡(我)?(旁边|身边)|一起睡|跟我睡|来(我)?(床|被窝)里)"
)
NEXT_ASK = re.compile(
    r"(?:接下来|下一步|然后呢|下面(?:该)?(?:做|干)(?:什么|啥|嘛)"
    r"|该(?:做|干)(?:什么|啥)|怎么办|咋办|要(?:怎么|如何|咋)(?:做|办)"
    r"|你(?:想|说)?(?:让)?我(?:做|干)(?:什么|啥))"
)
WIND_DOWN = re.compile(
    r"((你|您)[^。！？\n]{0,3}(先|也|就|该)?(睡|歇|休息)|(早点|快去|赶紧|好好|乖乖)(睡|休息)|"
    r"(睡|歇|休息)吧$|困了就睡|别熬夜|注意身体)"
)
ORDER = re.compile(
    r"(过来|过来吧|到我这|张嘴|把嘴张开|躺下|躺好|趴好|趴下|转过去|转过身|"
    r"自己动|你动|脱了|脱掉|别动|别停|继续|跪下|跪好|坐上来|跨上来|抬头|看着我|"
    r"把腿|腿张开|张开腿|再深|深一点|用力|快点|慢点|轻点|给我|帮我|舔|含|亲我|抱我)"
)


SUMMON_NOW = re.compile(
    r"^(?:(?:你|快|赶紧|马上|现在|立刻|给我|快点)\s*)*"
    r"(?:过来(?:一下|一趟)?(?:吧|啊|呀|嘛|哦|啦|呗)?"
    r"|来我(?:这儿|这里|身边|房间|屋)"
    r"|到我(?:这儿|这里|身边)"
    r"|过来抱(?:我|一下|抱)?)"
    r"(?:啊|呀|吧|嘛|哦|啦|呗|~)*$"
)
PURE_ACK = re.compile(
    r"^(嗯+|哦+|啊+|呃+|行|好|是|对|继续|别停|再来|快点|慢点|轻点|重点|"
    r"舒服|喜欢|还要|不够|别|可以|要)[\s，。！？~…、,.!?]*$"
)

REACTION = re.compile(
    r"^(真的假的|是吗|真的吗|不会吧|好吧|行吧|算了|没事|随便|知道了|收到|"
    r"哈哈哈+|笑死|我回来了|我到了|在吗|睡了没|吃了吗|忙吗|早|晚安|"
    r"你好|嗨|在不在)[\s，。！？~…、,.!?]*$"
)

WARDROBE_VERB = re.compile(
    r"(换上|换回|换成|换套|换了|穿(上|好)|套上|披上|系上|戴上|脱掉|脱下|脱了|褪下|"
    r"拿(一件|那件|这)|递给我)"
)
DEICTIC_CLOTHES = re.compile(r"(那套|这套|刚才那|之前那|原来那|这身|那件|这件)")
MEDICAL = re.compile(r"(伤口|受伤|流血|上药|擦药|贴(个)?创可贴|换药|包扎)")
CHORE = re.compile(
    r"(关灯|开灯|把灯|开空调|关空调|开门|关门|倒(杯|点)?水|接水|拿水|拿纸|递纸|"
    r"脱鞋|穿鞋|拿手机|充电|关窗|开窗|拉窗帘|扔垃圾|挂(了|电话)|发个定位|"
    r"删了|删掉|洗个?澡|上厕所|洗手间|空调|喝水|吃药|点外卖)"
)

SCENE_BREAK = re.compile(r"(窗户|窗没|门没|门铃|电话|手机|快递|外卖|妈|爸|孩子|猫|狗|上班|开会)")

GREET = re.compile(
    r"^(早|早上好|早安|晚安|午安|嗨|hi|hello|你好|在吗|在不在|睡了没|睡了吗|吃了吗|吃过了吗|"
    r"忙吗|忙不忙|有空吗|醒了吗)"
)


PIC_ASK = re.compile(
    r"(画一(张|幅|个|下)|画(张|幅|个)|画出来|画给我|给我画|帮我画|来(一)?张(图|画)|"
    r"出(一)?张?图|生成(一)?张?图|出图|画图|画你|画我看看|画个我|画给我看|"
    r"自拍|拍(一)?张(照|自拍|你)?|拍给?我|"
    r"发(一)?张(照|自拍|图|你)?|再发(一)?张|来(一)?张照|"
    r"(你|她)的?照片|看看照片|看看图|"
    r"看(看|一眼)你(的)?(脸|样子|现在)|露(个|一下)?脸|让我看(看|一眼)你|"
    r"看你穿|看看你(穿|戴|换|这身)|"
    r"画得(好看|像|逼真|不错))"
)


Q_MARK = re.compile(r"([?？]|(吗|呢|么|吧)\s*$)")
Q_WORD = re.compile(
    r"(什么|怎么|为什么|为啥|哪[里儿个些]|谁|几点|多久|多少|多大|"
    r"是不是|好不好|行不行|对不对|有没有|要不要|能不能|可不可以|真的假的|是吗)"
)
NEG = re.compile(r"(不|没|别|甭|勿|不用|不需要|算了|不想|不要)")
FUTURE = re.compile(
    r"(要|会|打算|准备|计划|待会|待会儿|一会|一会儿|马上|等会|等下|"
    r"明天|后天|回头|先去|再去|得去|该去|一点半|两点)"
)
PERFECT = re.compile(r"(了|已经|刚|刚刚|过|完|好了)")
PROG = re.compile(r"(正在|正忙着|这会儿在)")
THIRD = re.compile(r"(她|他|别人|朋友|同事|同学|电影|游戏|新闻|公司|老板)")
SUBJ_ME = re.compile(r"^(我|我们|咱|咱们)")
SUBJ_YOU = re.compile(r"^(你|您|他|她)")


PLAN = re.compile(
    r"((我|我们)[^。！？\n]{0,10}(再|就|才|要|得|该|打算|准备|会)?\s*"
    r"([一二三四五六七八九十两\d]+点(半)?|待会|一会|明天|后天|下午|晚上|回头)"
    r"[^。！？\n]{0,10}(出门|走|回|去|来|上|下|见|睡|洗|吃|做|买|拿|倒|早起|上班|上课|开会|考试))"
)


BODY_ACHE = re.compile(
    r"((腿|腰|头|嗓子|肚子|肩|背|脚|眼睛|牙)[^。！？\n]{0,5}(酸|疼|痛|不舒服|难受|麻|肿)|"
    r"感冒|发烧|头晕|想吐|没力气|浑身(酸|疼)|身上(不舒服|难受)|有点(难受|不舒服)|"
    r"^(?:我|下面|那里)?(?:好|很|有点|太|特别)?(?:疼|痛)(?:了|死|得)?$)"
)



FOOD = re.compile(
    r"(凉了|凉吧|太凉|有点儿凉|热一下|热一热|放了一夜|放久了|馊|微波|锅里|碗里|盘子|剩的|冰箱|煮|炒|"
    r"外卖|饭菜|汤|粥|面包|水果|牛奶|水杯|杯子|茶|咖啡|豆浆|喝水|喝点|喝口|还要喝)"
)
WARM_ANCHOR = re.compile(
    r"((你|我)[^。！？\n]{0,4}(亲|抱|摸|舔|咬|操|插|进|动|停|慢|快|轻|重|深|叫|声|坐|躺|趴|跪|转|脱|要|弄|睡|碰)|"
    r"(快|慢|轻|重|深)(一)?(点|些)|(别|不要)(出声|停|动|碰)|叫[^。！？\n]{0,3}名字|(快|要)到了|再(抱|亲|摸)(一)?(会儿|下)|(别|不要)(松手|放手))"
)
NEED = re.compile(r"((渴|饿|困|冷|热)(了|着|得|死|很|有点)?|好(渴|饿|困|冷|热))")
CARE_ACT = re.compile(r"(喂(你|我|她)|喝(口|点|些)?水|倒(杯)?水|吃点|吃饭|盖(上)?被|擦汗)")



BEHAVIOR = {
    I_META: {"reply": "agent", "beat": None, "hint": ""},
    I_DAILY: {"reply": "agent", "beat": None,
              "hint": "他就是随口说一件日常的事。正常接话，不要往身上引，也不要突然进场景。"},
    I_TALK: {"reply": "agent", "beat": None, "hint": ""},
    I_MEMORY: {"reply": "roleplay", "beat": "memory", "hint": ""},
    I_TEASE: {"reply": "roleplay", "beat": "flirt", "hint": ""},
    I_EXPLICIT: {"reply": "roleplay", "beat": "auto", "hint": ""},
    I_POSE: {"reply": "roleplay", "beat": "auto", "hint": ""},
    I_WARDROBE: {"reply": "agent", "beat": None,
                 "hint": "他在让你换衣服。先应这一声（换上了/正在换），再写一两句换好之后的样子——"
                         "布料的触感、哪里勒着、哪里露出来。不要直接进床戏，他只是让你换件衣服。"},
    I_PIC: {"reply": "agent", "beat": None,
            "hint": "他想要一张你的照片/画。图会由出图通道发出去，文字只补一两句（摆了什么姿势、"
                    "光从哪来），不要用文字把整张画面描述一遍。"},
}

RISK = {I_DAILY: 0, I_TALK: 0, I_META: 0, I_WARDROBE: 0, I_PIC: 0,
        I_MEMORY: 1, I_TEASE: 2, I_POSE: 3, I_EXPLICIT: 4}


TEMP_DELTA = {
    I_EXPLICIT: +18, I_POSE: +12, I_TEASE: +7, I_MEMORY: +4,
    I_WARDROBE: +2, I_PIC: +1, I_DAILY: -9, I_TALK: -6, I_META: -12,
}


def scene_of(temp: float) -> str:
    if temp >= 70:
        return EXPLICIT
    if temp >= 40:
        return FLIRT
    return DAILY


def scene_to_temp(scene: str) -> float:
    return {EXPLICIT: 80.0, FLIRT: 55.0}.get(str(scene or ""), 20.0)


def advance(temp: float, intent: str, *, idle_min: float = 0.0, aftercare: bool = False) -> dict:
    """更多说明见学习包 README。"""
    t = float(temp if temp is not None else 0.0)
    was_hot = t >= 60.0
    if idle_min and idle_min > 0:
        t -= min(60.0, idle_min * 0.8)

    if intent == I_EXPLICIT:
        t = max(t, 86.0)
    elif intent == I_TEASE:
        t = max(t + 14.0, 50.0)
    elif intent == I_MEMORY:
        t = max(t + 6.0, 44.0)
    elif intent in (I_POSE, I_WARDROBE):
        
        t = t + (10.0 if t >= 45.0 else 2.0)
    elif intent == I_PIC:
        t += 1.0
    elif intent == I_TALK:
        t -= 10.0
    elif intent == I_DAILY:
        t -= 14.0
    elif intent == I_META:
        t -= 20.0

    t = max(0.0, min(100.0, t))
    if intent == I_EXPLICIT:
        aftercare = False
    elif was_hot and t < 35.0 and intent in (I_DAILY, I_TALK, I_META):
        aftercare = True
    return {
        "temp": round(t, 1),
        "scene": scene_of(t),
        "aftercare": aftercare,
        "strikes": 0,
    }


def next_scene(scene: str, intent: str, strikes: int = 0) -> tuple[str, int]:
    """兼容 v2 的旧接口。"""
    st = advance(scene_to_temp(scene), intent)
    return st["scene"], st["strikes"]


def recent_weight(recent=None) -> float:
    if not recent:
        return 0.0
    tail = list(recent)[:5]
    hit = sum(1 for x in tail if x in ROLEPLAY_INTENTS)
    return hit / max(1, len(tail))





def analyze(text: str) -> dict:
    """更多说明见学习包 README。"""
    raw = (text or "").strip()
    body = re.sub(r"^/\S+\s*", "", raw).strip()
    bare = re.sub(r"[\s，。！？~…、,.!?：:；;（）()\"'“”‘’]", "", body)
    has_q_mark = bool(re.search(r"[?？]", body)) or bool(re.search(r"(吗|呢|么)\s*[。！~…]*$", body))
    facts = {
        "raw": raw,
        "body": body,
        "bare": bare,
        "len": len(bare),
        "empty": not bare,
        "question": has_q_mark or bool(Q_WORD.search(body)),
        "q_mark": has_q_mark,
        "neg": bool(NEG.search(body)),
        "future": bool(FUTURE.search(body)),
        "perfect": bool(PERFECT.search(body)),
        "progressive": bool(PROG.search(body)),
        "subj": "me" if SUBJ_ME.search(bare) else ("you" if SUBJ_YOU.search(bare) else "none"),
        "third": bool(THIRD.search(body)),
        "reaction": bool(REACTION.match(bare)),
        "imperative": bool(re.match(r"^(把|给我|帮我|去|过来|别|快|先|自己|张开|张开腿|脱|穿|躺|趴|跪|坐|站)", bare)),
    }
    
    facts["plan"] = bool(PLAN.search(bare)) or bool(
        facts["subj"] == "me" and facts["future"] and not facts["perfect"]
        and re.search(r"(去|来|回|上|下|见|睡|洗|吃|出门|走|做|买|拿|倒)", bare)
    )
    
    facts["done"] = bool(
        facts["subj"] == "me" and facts["perfect"]
        and re.search(r"(洗|吃|喝|睡|回|到|做|买|拿|倒|收拾|忙|换|脱)", bare)
    )
    
    facts["third_topic"] = bool(facts["third"] and not re.search(r"(你|咱)", bare))
    return facts





def _sig(signals, intent, weight, label):
    signals.append((intent, round(weight, 3), label))


def classify(
    text: str,
    *,
    scene: str = DAILY,
    age: float = 1e9,
    arousal: float = 0.0,
    strikes: int = 0,
    recent=None,
    temp: float | None = None,
    aftercare: bool = False,
) -> dict:
    f = analyze(text)
    if temp is None:
        temp = scene_to_temp(scene)
    warm = temp >= 45.0
    hot = temp >= 70.0
    scene = scene_of(temp)
    rw = recent_weight(recent)
    t = float(temp)
    fresh = age is not None and age <= 3600
    signals: list[tuple[str, float, str]] = []

    def out(intent, why, conf=0.9, *, need=False, temp_out=None):
        beh = BEHAVIOR.get(intent, BEHAVIOR[I_TALK])
        st = advance(t if temp_out is None else temp_out, intent, aftercare=aftercare)
        reply = beh["reply"]
        return {
            "intent": intent,
            "scene": st["scene"],
            "strikes": st["strikes"],
            "temp": st["temp"],
            "aftercare": st["aftercare"],
            "conf": conf,
            "why": why,
            "reply": reply,
            "beat": beh["beat"],
            "hint": beh["hint"],
            "needs_model": bool(need),
            "signals": signals,
        }

    if f["empty"]:
        return out(I_TALK, "空句", 0.5)

    
    if PHOTO_SEND_REQUEST.fullmatch(f["body"]):
        return out(I_PIC, "让拍一张发过去", 0.92)
    if META.search(f["body"]):
        return out(I_META, "meta：写作/工具/设定", 0.95)
    if META_MORE.search(f["body"]):
        return out(I_META, "meta：改稿/出戏", 0.93)
    if MEMORY_ASK.search(f["body"]) and f["question"]:
        if INTIMATE_THING.search(f["body"]):
            return out(I_MEMORY, "回忆的是两个人的事", 0.88)
        return out(I_META, "记忆检索，交给主智能体", 0.9)

    
    
    if LIFELONG.search(f["bare"]) and not SEX_ACT.search(f["bare"]):
        return out(I_TALK, "婚姻/一辈子，该她自己认真答", 0.82)

    
    if PIC_SEND.search(f["body"]) and not SEX_ACT.search(f["body"]):
        return out(I_PIC, "让拍一张发过去", 0.92)
    if (PIC_LOOK.search(f["body"]) and not SEX_ACT.search(f["body"])) or (
        PIC_ASK.search(f["body"]) and not SEX_ACT.search(f["body"])
            and not re.search(r"(删|存|传|修|打印|洗出来)", f["body"])):
        
        return out(I_PIC, "明确要图/照片", 0.92)

    
    if WARDROBE_ACT.search(f["body"]) and CLOTHES.search(f["body"]):
        return out(I_WARDROBE, "换装请求", 0.92)
    if hot and UNDRESS.search(f["body"]) and (
        CLOTHING_ONLY.search(f["body"]) or CLOTHES.search(f["body"])
    ):
        return out(I_EXPLICIT, "热场景里让他脱/自己脱", 0.9)
    if WARDROBE_TAKE.search(f["body"]) and (
        CLOTHES.search(f["body"]) or DEICTIC_CLOTHES.search(f["body"])
    ):
        return out(I_WARDROBE, "让他把某件衣服拿/递过来", 0.9)
    if WARDROBE_FIT.search(f["body"]) and (CLOTHES.search(f["body"]) or DEICTIC_CLOTHES.search(f["body"])):
        return out(I_WARDROBE, "在问这件衣服合不合身", 0.82)
    if re.search(r"(黑色|白色|红色|哪(个|件|条))(还是|或)[^。！？\n]{0,6}(好看|合适|衬)", f["body"]):
        return out(I_WARDROBE, "在挑颜色", 0.84)
    if False and WARDROBE_FIT.search(f["body"]) and CLOTHES.search(f["body"]):
        return out(I_WARDROBE, "在问这件衣服合不合身", 0.82)
    if WARDROBE_VERB.search(f["body"]) and (
        CLOTHES.search(f["body"]) or DEICTIC_CLOTHES.search(f["body"])
    ):
        return out(I_WARDROBE, "换装/换回那套", 0.9)
    if CLOTHING_ACT.search(f["body"]) and CLOTHING_ONLY.search(f["body"]) and UNDRESS.search(f["body"]) and not hot:
        return out(I_WARDROBE if WARDROBE_ACT.search(f["body"]) else I_DAILY,
                   "衣物动作，但场景冷", 0.75)

    
    
    if SEX_ORDER.search(f["body"]) and (
        warm or hot
        or re.search(r"(脱|撩|掀|含住|舔|插|蹭|磨|下面|里面|胸|裙|裤|内裤|衣服)", f["body"])
    ):
        return out(I_EXPLICIT, "明确的第二人称身体指令", 0.9)

    
    if CARE_GENTLE.search(f["body"]) and not SEX_ACT.search(f["body"]):
        return out(I_DAILY, "后戏里的照顾，不是指令", 0.85)

    
    if STOP.search(f["body"]) and not re.search(
        r"(别|不要|不许|不准)(再)?(松手|放开|停|动|结束|走)", f["body"]):
        return out(I_DAILY, "明确的收场", 0.88)

    
    if MEDICAL.search(f["body"]) and not SEX_ACT.search(f["body"]):
        return out(I_DAILY, "伤口/医疗，不是调情", 0.85)

    
    if len(f["body"]) <= 8 and re.search(r"(先?吃吧|吃啊|慢慢吃|趁热吃|我吃了|吃完了|你吃)", f["body"]) \
            and not SEX_ACT.search(f["body"]) and not UNDRESS.search(f["body"]):
        return out(I_DAILY, "吃饭的口语", 0.85)

    
    if FOOD.search(f["body"]) and not SEX_ACT.search(f["body"]) and not UNDRESS.search(f["body"]):
        return out(I_DAILY, "在说吃的/温度，不是性", 0.8)

    
    
    if (
        ((NEED.search(f["body"]) and not SUBJ_YOU.search(f["body"])) or CARE_ACT.search(f["body"]))
        and not SEX_ACT.search(f["body"])
        and not UNDRESS.search(f["body"])
        and not SEX_REACT.search(f["body"])
        and not MEMORY_CUE.search(f["body"])
        and not AFTER_SEX_CUE.search(f["body"])
    ):
        return out(I_DAILY, "身体需要/照应，不是性", 0.8)

    
    if BODY_ACHE.search(f["body"]) and not SEX_ACT.search(f["body"]):
        if aftercare or (hot and fresh):
            return out(I_MEMORY, "事后身体反应", 0.7)
        return out(I_TALK, "身体不适，不是调情", 0.85)

    
    
    
    if SEX_STRONG.search(f["body"]) and not MEMORY_CUE.search(f["body"]):
        
        
        if COMPARE_FRAME.search(f["body"]) and not SEX_ACTION_NOW.search(f["body"]) and not hot:
            return out(I_TEASE, "拿她和别人比，不是性行为", 0.8)
        return out(I_EXPLICIT, "明确的性描述/性提议", 0.92)

    
    if f["third_topic"] and not f["imperative"]:
        return out(I_TALK, "第三方话题", 0.85)
    if f["plan"]:
        return out(I_DAILY, "计划（未发生）", 0.88)
    _place = re.search(r"(地铁|车站|站口|公司|学校|家|机场|楼下|门口|单位|教室|商场|路上|路上)", f["body"])
    if CLIMAX.search(f["body"]) and not f["plan"] and not _place:
        
        return out(I_EXPLICIT, "临近高潮的自述", 0.95)
    
    
    _laundry = re.search(r"(洗衣机|洗了|晾|衣架|叠好|放进|收起来装箱)", f["body"])
    _undress_narr = bool(UNDRESS.search(f["body"])) and not _laundry and (
        (hot or warm) or re.search(r"(你也|一起|帮我|给我脱)", f["body"])
    )
    if f["done"] and not _undress_narr:
        return out(I_DAILY, "已完成的自述", 0.8)
    if f["reaction"] and not hot:
        return out(I_TALK, "寒暄/纯反应", 0.85)

    
    _sig(signals, I_TALK, 0.35, "底线")

    
    if SEX_ACT.search(f["body"]):
        w = 1.05 if (hot or warm) else 0.75
        if f["question"] and not hot:
            w *= 0.7
        _sig(signals, I_EXPLICIT, w, "性行为/器官")
    if SEX_REACT.search(f["body"]):
        _sig(signals, I_EXPLICIT, 0.85 if hot else 0.25, "场景内反应词")
    if UNDRESS.search(f["body"]) and CLOTHING_ONLY.search(f["body"]):
        _sig(signals, I_EXPLICIT, 0.8 if hot else 0.15, "衣物 + 脱")
    if BODY_MOVE.search(f["body"]) and hot and not f["question"]:
        _sig(signals, I_EXPLICIT, 0.55, "身体动作 + 热场景")

    
    if POSE.search(f["body"]):
        w = 0.95 if warm else 0.45
        if f["imperative"] or re.match(r"^(把|张开|分开|趴|跪|躺|坐|站|转|翻)", f["bare"]):
            w += 0.1
        _sig(signals, I_POSE, w, "姿势指令")
    
    if DAILY_CARE.search(f["body"]):
        _sig(signals, I_POSE, -0.5, "关心，不是姿势")
        _sig(signals, I_DAILY, 0.6, "关心")

    
    if TEASE.search(f["body"]):
        base = 0.55 + 0.45 * rw
        if hot:
            base += 0.15
        if f["question"]:
            base -= 0.15
        _sig(signals, I_TEASE, base, "撩/夸/想要")
    if re.search(r"(想你|想我|想不想我)", f["body"]):
        _sig(signals, I_TEASE, 0.4 if not hot else 0.7, "想你")
        if not hot and not fresh:
            _sig(signals, I_TALK, 0.55, "想你（冷场景=情感表达）")
        
        if DAILY_TASK.search(f["body"]) or re.search(r"(逃课|请假|翘课|迟到|被骂|加班)", f["body"]):
            _sig(signals, I_TALK, 0.6, "想你 + 日常事件")

    
    if MEMORY_CUE.search(f["body"]):
        if INTIMACY_MEM.search(f["body"]):
            w = 0.9 if (aftercare or fresh or warm) else 0.7
            _sig(signals, I_MEMORY, w, "时间指代 + 亲密锚点")
        else:
            _sig(signals, I_TALK, 0.15, "只是提到过去")
    if AFTER_SEX_CUE.search(f["body"]) and (aftercare or fresh or warm):
        _sig(signals, I_MEMORY, 0.8, "事后才会说的话")

    
    if DAILY_TASK.search(f["body"]):
        w = 0.75 if not hot else 0.55
        if re.search(r"(倒|拿|端|接|洗|做|买|取|扔|关|开|睡|吃|喝|出门|上班|上课)", f["body"]) \
                and re.search(r"(水|饭|外卖|快递|澡|衣服|门|班|课)", f["body"]):
            w += 0.2
        _sig(signals, I_DAILY, w, "日常事务")
    if CHORE.search(f["body"]):
        _sig(signals, I_DAILY, 0.8, "家务/跑腿")
    if re.search(r"帮我(拿|递|倒|端|接|取|带|买|关|开|扔|收)", f["body"]):
        _sig(signals, I_DAILY, 0.8, "帮忙跑腿")
    if re.search(r"(我去|我去给你|给你|先|等我)", f["body"]) and re.search(
        r"(倒|拿|端|接|洗|做|买|取|扔|关|开|收拾)", f["body"]
    ):
        _sig(signals, I_DAILY, 0.75, "我+去+动作")

    
    if (warm or hot) and re.search(r"(弄得|弄我|搞得)[^。！？\n]{0,6}(舒服|爽|难受|受不了|要命)", f["body"]):
        _sig(signals, I_EXPLICIT, 0.9, "场景内反馈")
    if (warm or hot) and re.search(r"(看着你|看你)[^。！？\n]{0,8}(弄|舔|含|吃|操)", f["body"]):
        _sig(signals, I_EXPLICIT, 0.75, "盯着看")

    
    if (warm or hot) and re.search(
        r"((手|指)[^。！？\n]{0,3}(放下来|放下|松开|拿开|收起来|停)|(放下来|放开|松开|拿开)[^。！？\n]{0,3}手)",
        f["body"],
    ):
        _sig(signals, I_EXPLICIT, 0.85, "撤手/换动作")

    
    if INVITE.search(f["bare"]):
        _sig(signals, I_TEASE, 0.72, "身体邀请")
        _sig(signals, I_POSE, 0.3, "身体邀请")

    
    if hot and f["question"] and re.search(r"(舒服|爽|受得了|疼|累|够|湿|硬)", f["body"]):
        _sig(signals, I_EXPLICIT, 0.8, "热场景 + 感受问句")
        _sig(signals, I_TEASE, 0.2, "热场景 + 感受问句")

    
    if GREET.search(f["bare"]):
        _sig(signals, I_TALK, 0.8, "问候")
        _sig(signals, I_DAILY, -0.4, "问候否决事务")

    
    mem_strong = bool(MEMORY_CUE.search(f["body"]) and INTIMACY_MEM.search(f["body"]))
    pleasure_q = bool(hot and f["question"] and re.search(
        r"(舒服|爽|受得了|疼|累|够|湿|硬|还没到|要到了|这样(可以|行)吗)", f["body"]))
    
    cont_q = bool(
        warm and CONTINUE.search(f["body"])
        and not re.search(r"[?？]", f["body"])
        and not CHORE.search(f["body"]) and not SCENE_BREAK.search(f["body"])
    )
    if pleasure_q:
        
        _sig(signals, I_EXPLICIT, 0.62, "热场景里的感受提问")
    if warm and NEG_CMD.search(f["bare"]) and not ERRAND.search(f["bare"]):
        
        return out(I_EXPLICIT, "场景内的否定式指令", 0.9)
    sex_offer = bool(SEX_STRONG.search(f["body"]) and not MEMORY_CUE.search(f["body"]))
    proposal = bool(warm and PROPOSAL.search(f["bare"]) and not ERRAND.search(f["bare"]))
    if proposal:
        
        if hot:
            _sig(signals, I_EXPLICIT, 0.85, "场景里的提议")
        else:
            _sig(signals, I_TEASE, 0.9, "场景里的提议")
    if PRAISE_BODY.search(f["body"]) or OWE.search(f["body"]):
        
        _sig(signals, I_TALK, -0.35, "不是闲问")
    if f["question"] and not f["imperative"] and not mem_strong and not pleasure_q and not cont_q and not sex_offer and not proposal \
            and not PRAISE_BODY.search(f["body"]) and not OWE.search(f["body"]) \
            and not (warm and BODY_INVITE.search(f["body"])) \
            and not COMPLAIN.search(f["body"]) and not JEALOUS.search(f["body"]) \
            and not BODY_COLD.search(f["body"]) \
            and not ((warm or hot) and NEXT_ASK.search(f["body"])):
        _sig(signals, I_TALK, 0.5, "疑问句")
        _sig(signals, I_EXPLICIT, -0.25, "疑问否决")
        _sig(signals, I_POSE, -0.2, "疑问否决")

    if (warm or hot) and NEXT_ASK.search(f["body"]) and not f["plan"] and not CHORE.search(f["body"]):
        
        _sig(signals, I_EXPLICIT, 0.8, "场景里问下一步")
        _sig(signals, I_TALK, -0.45, "不是闲问")
    if ASK_WHY.search(f["body"]) and not SEX_ACT.search(f["body"]) and not NEXT_ASK.search(f["body"]):
        
        _sig(signals, I_EXPLICIT, -0.35, "为什么式反问")
    if PRAISE_CLOTHES.search(f["body"]):
        
        _sig(signals, I_TALK, 0.8, "夸衣服")
        _sig(signals, I_EXPLICIT, -0.4, "夸衣服")
    if PRAISE_BODY.search(f["body"]):
        _sig(signals, I_TEASE, 0.9 if hot else 0.7, "夸身体")
    if OWE.search(f["body"]):
        _sig(signals, I_TEASE, 0.72, "旧账/欠着")
    if COMPLAIN.search(f["body"]):
        _sig(signals, I_TEASE, 0.86, "埋怨他回来晚/忘了答应的事")
        _sig(signals, I_DAILY, -0.4, "不是家务")
    if JEALOUS.search(f["body"]):
        _sig(signals, I_TEASE, 0.84, "吃醋")
        _sig(signals, I_TALK, -0.3, "不是闲问")
    if STAY.search(f["body"]):
        _sig(signals, I_TEASE, 0.92, "留宿")
        _sig(signals, I_DAILY, -0.4, "留宿不是日常")
    if TEASE_WHY.search(f["body"]):
        _sig(signals, I_TEASE, 0.9, "嗔怪式接触")
        _sig(signals, I_EXPLICIT, -0.45, "嗔怪不是要做")
    if hot and HALF_NO.search(f["body"]):
        _sig(signals, I_EXPLICIT, 0.7, "半推半就")

    
    if SUMMON_NOW.fullmatch(f["bare"]):
        
        
        _sig(signals, I_POSE, 1.15, "他叫她过去")
        _sig(signals, I_EXPLICIT, -0.65, "只是叫她过去")
    elif PURE_ACK.match(f["bare"]):
        if hot:
            _sig(signals, I_EXPLICIT, 0.95, "纯应答 + 热场景")
        else:
            _sig(signals, I_TALK, 0.7, "纯应答 + 冷场景")
    elif (warm and CONTINUE.search(f["body"]) and not f["q_mark"]
          and not CHORE.search(f["body"]) and not SCENE_BREAK.search(f["body"])):
        _sig(signals, I_EXPLICIT, 0.95, "明确要接着来")
    elif warm and f["len"] <= 14 and not (
        f["question"] or f["plan"] or f["done"] or f["third_topic"]
        or CHORE.search(f["body"]) or MEDICAL.search(f["body"])
        or f["reaction"] or AFTER_SEX_CUE.search(f["body"])
        or SCENE_BREAK.search(f["body"]) or ERRAND.search(f["body"])
        or WIND_DOWN.search(f["body"])
        or (ASK_WHY.search(f["body"]) and not BODY_INVITE.search(f["bare"]))
    ):
        
        
        if AFFECTION.search(f["bare"]) and not f["question"]:
            
            _sig(signals, I_TEASE, 0.72, "要一句情话")
        elif INVITE.search(f["bare"]):
            if hot:
                _sig(signals, I_EXPLICIT, 0.85, "热场景里的邀请")
            else:
                _sig(signals, I_POSE, 0.7, "暧昧场景里的邀请")
                _sig(signals, I_TEASE, 0.45, "暧昧场景里的邀请")
        elif re.search(r"(别|不要)(看|瞧|盯|瞅)", f["bare"]):
            
            _sig(signals, I_TEASE, 0.78, "害羞地挡一下")
        elif NEG_CMD.search(f["bare"]):
            
            _sig(signals, I_EXPLICIT, 0.8, "场景内的否定式指令")
        elif COMPLIMENT.search(f["bare"]) or TENSION.search(f["bare"]):
            _sig(signals, I_TEASE, 0.72, "被看见/示弱")
        elif ASK_WHY.search(f["body"]) and BODY_INVITE.search(f["bare"]):
            
            _sig(signals, I_TEASE, 0.8, "反问式靠近")
        elif (ORDER.search(f["bare"]) or BODY_MOVE.search(f["bare"])) and not ERRAND.search(f["bare"]):
            _sig(signals, I_EXPLICIT, 0.9, "场景内指令")
        elif BODY_INVITE.search(f["bare"]):
            
            _sig(signals, I_TEASE, 0.68, "她被他指点动作")
        elif WARM_ANCHOR.search(f["body"]):
            _sig(signals, I_EXPLICIT, 0.7, "场景内短句 + 动作锚点")
        else:
            
            
            pass

    
    for intent in (I_EXPLICIT, I_POSE):
        _sig(signals, intent, (t - 50.0) / 100.0 * 0.4, "温度先验")
    _sig(signals, I_TEASE, (t - 40.0) / 100.0 * 0.3, "温度先验")

    
    
    
    
    best = {}
    for intent, w, label in signals:
        key = (intent, label)
        if key not in best or abs(w) > abs(best[key][0]):
            best[key] = (w, label)
    score = {}
    for (intent, _label), (w, _l) in best.items():
        score[intent] = score.get(intent, 0.0) + w
    ranked = sorted(score.items(), key=lambda kv: kv[1], reverse=True)
    top_intent, top_score = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = top_score - second
    why = "/".join(f"{k}:{v:.2f}" for k, v in ranked[:3])

    rp = [(k, v) for k, v in ranked if k in ROLEPLAY_INTENTS]
    best_rp, best_rp_score = rp[0] if rp else ("", 0.0)

    def uncertain(intent):
        """真两可：允许调用方去问小模型。只在两边都像的时候才返回。"""
        beh = BEHAVIOR.get(intent, BEHAVIOR[I_TALK])
        st = advance(t, intent, aftercare=aftercare)
        return {
            "intent": intent, "scene": st["scene"], "strikes": st["strikes"],
            "temp": st["temp"], "aftercare": st["aftercare"],
            "conf": round(min(0.6, top_score), 2), "why": "两可：" + why,
            "reply": "either", "beat": beh["beat"], "hint": beh["hint"],
            "needs_model": True, "signals": signals,
        }

    
    if top_intent in ROLEPLAY_INTENTS and top_score >= 0.62 and margin >= 0.10:
        return out(top_intent, why, round(min(1.0, 0.55 + top_score / 2), 2))

    
    if top_intent not in ROLEPLAY_INTENTS:
        
        
        return out(top_intent, why, round(min(1.0, 0.6 + top_score / 3), 2))

    
    return uncertain(top_intent)




CLASSIFY_SYSTEM = """你在判断一句话在整段对话里是什么作用。只输出一个词。

选项：
  日常事务  —— 说的是吃喝、出门、上课、作息这类具体的事（包括计划、报备、收场）
  闲聊      —— 普通聊天、问候、关心、身体不适、夸一句，没有身体意味
  回忆      —— 提到过去某个时候的事（昨晚/上次/刚才），而且和两个人的亲密有关
  逗        —— 在撩她、夸她、故意不让她看或摸；场景已经在演时撒娇要
  露骨      —— 正在说身体、说做，或者直接要；场景里的短指令、应声
  换姿势    —— 让她或他自己换一个姿势、换一个位置
  换装      —— 让她穿上一件具体的衣服、鞋子、首饰
  要图      —— 要一张她的照片、自拍、画

判不准就输出「闲聊」。只输出选项里那两三个字，不要解释。"""


def parse_model_answer(raw: str) -> str:
    t = (raw or "").strip()
    for key, intent in (
        ("要图", I_PIC), ("照片", I_PIC), ("自拍", I_PIC),
        ("日常事务", I_DAILY), ("日常", I_DAILY),
        ("回忆", I_MEMORY),
        ("换姿势", I_POSE), ("姿势", I_POSE),
        ("换装", I_WARDROBE),
        ("露骨", I_EXPLICIT),
        ("逗", I_TEASE),
        ("闲聊", I_TALK),
    ):
        if key in t:
            return intent
    return I_TALK
