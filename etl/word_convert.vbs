Option Explicit

Dim args, src, dst, word, doc
Set args = WScript.Arguments
If args.Count < 2 Then
    WScript.Echo "usage: word_convert.vbs <source> <destination>"
    WScript.Quit 1
End If
src = args(0)
dst = args(1)

Set word = CreateObject("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
On Error Resume Next
Set doc = word.Documents.Open(src, False, True)
If Err.Number <> 0 Then
    WScript.Echo "OPEN_FAIL " & Err.Description
    word.Quit
    WScript.Quit 2
End If
doc.SaveAs2 dst, 16
If Err.Number <> 0 Then
    WScript.Echo "SAVE_FAIL " & Err.Description
    doc.Close 0
    word.Quit
    WScript.Quit 3
End If
doc.Close 0
word.Quit
WScript.Echo "OK " & dst
