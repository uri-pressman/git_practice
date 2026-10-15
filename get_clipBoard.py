import win32clipboard

all_clips = []
while True:
    try:
        #opens reads and closes clipboard
        win32clipboard.OpenClipboard()
        data = win32clipboard.GetClipboardData()
        win32clipboard.CloseClipboard()
    except Exception as e:
        pass
    # if not in the list (if not printed yet) prints the clipped text
    if data not in all_clips:
        all_clips.append(data)
        print(data)
